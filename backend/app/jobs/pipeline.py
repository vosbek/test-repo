import asyncio
import json
import uuid
import logging
from app.db.store import create_job, update_job_progress, complete_job, fail_job
from app.services.analysis.pipeline import run_analysis_pipeline
from app.services.generation.planner import WikiPlanner
from app.services.generation.writer import WikiWriter
from app.llm.factory import get_llm_client

logger = logging.getLogger(__name__)


async def run_wiki_pipeline(job_id: str, repo_url: str, token: str = ""):
    """Full end-to-end pipeline: analyze → plan → write → store."""
    llm = get_llm_client()

    async def progress(step: str, pct: int):
        await update_job_progress(job_id, step, pct)

    try:
        # Phase 1: Analyze repository
        result = await run_analysis_pipeline(repo_url, token, progress_callback=progress)

        # Phase 2: Synthesize architecture
        await progress("Synthesizing architecture", 70)
        planner = WikiPlanner(llm)
        file_list = [f.path for f in result.files]
        entity_summary = f"{result.knowledge_graph.node_count()} entities extracted"
        graph_summary = await planner.synthesize_architecture(
            repo_name=result.repo_name,
            file_list=file_list,
            entity_summary=entity_summary,
            module_graph=json.dumps(result.knowledge_graph.to_dict()["nodes"][:50]),
        )

        # Phase 3: Plan TOC
        await progress("Planning wiki structure", 78)
        toc = await planner.plan(
            repo_name=result.repo_name,
            graph_summary=graph_summary,
            file_list=file_list,
        )
        logger.info(f"TOC planned: {len(toc.sections)} sections")

        # Phase 4: Generate pages
        writer = WikiWriter(
            llm=llm,
            vector_store=result.vector_store,
            knowledge_graph=result.knowledge_graph,
            repo_path=result.repo_path,
            repo_name=result.repo_name,
        )

        pages = []
        for i, section in enumerate(toc.sections):
            pct = 80 + int(18 * (i / max(len(toc.sections), 1)))
            await progress(f"Writing: {section.title}", pct)
            try:
                page = await writer.write_page(section, toc)
                pages.append({
                    "number": section.number,
                    "title": section.title,
                    "slug": section.slug,
                    "description": section.description,
                    "source_files": section.source_files,
                    "content": page.content,
                    "citation_accuracy": (
                        page.valid_citations / page.citation_count
                        if page.citation_count > 0 else 1.0
                    ),
                })
            except Exception as e:
                logger.error(f"Failed to write section {section.number}: {e}")

        wiki_data = {
            "repo_url": repo_url,
            "owner": result.owner,
            "repo_name": result.repo_name,
            "title": toc.title,
            "summary": toc.summary,
            "pages": pages,
        }

        graph_data = result.knowledge_graph.to_dict()

        await complete_job(job_id, json.dumps(wiki_data), json.dumps(graph_data))
        logger.info(f"Job {job_id} completed: {len(pages)} pages generated")

    except Exception as e:
        logger.exception(f"Job {job_id} failed: {e}")
        await fail_job(job_id, str(e))


def start_wiki_job(repo_url: str, token: str = "") -> str:
    """Enqueue a wiki generation job. Returns job_id."""
    from app.services.ingestion.cloner import parse_repo_url
    owner, repo_name, _ = parse_repo_url(repo_url)
    job_id = str(uuid.uuid4())

    async def run():
        await create_job(job_id, repo_url, owner, repo_name)
        await run_wiki_pipeline(job_id, repo_url, token)

    asyncio.create_task(run())
    return job_id
