import logging
from dataclasses import dataclass
from app.llm.base import LLMClient
from app.services.generation.planner import WikiSection, WikiTOC
from app.services.generation.citations import CitationVerifier, format_citation
from app.services.generation.diagrams import MermaidValidator, extract_mermaid_blocks, replace_mermaid_blocks
from app.services.vectorstore.chroma import VectorStore
from app.services.analysis.graph import KnowledgeGraph
from app.prompts.wiki import PAGE_GENERATION_PROMPT
from app.llm.factory import get_embedding_client

logger = logging.getLogger(__name__)


@dataclass
class WikiPage:
    section: WikiSection
    content: str          # Final validated markdown
    citation_count: int
    valid_citations: int
    mermaid_count: int
    valid_mermaid: int


class WikiWriter:
    def __init__(
        self,
        llm: LLMClient,
        vector_store: VectorStore,
        knowledge_graph: KnowledgeGraph,
        repo_path: str,
        repo_name: str,
    ):
        self._llm = llm
        self._store = vector_store
        self._graph = knowledge_graph
        self._repo_path = repo_path
        self._repo_name = repo_name
        self._citation_verifier = CitationVerifier(repo_path)
        self._mermaid_validator = MermaidValidator()
        self._embedder = get_embedding_client()

    async def write_page(self, section: WikiSection, toc: WikiTOC) -> WikiPage:
        # 1. Retrieve relevant code chunks
        query = f"{section.title}: {section.description}"
        query_vec = await self._embedder.embed(query)
        results = self._store.search(query_vec, top_k=12)

        # Also search per source file
        for sf in section.source_files[:3]:
            file_results = self._store.search(
                query_vec, top_k=4,
                where={"file_path": sf}
            )
            results.extend(file_results)

        # Deduplicate by text
        seen = set()
        unique_results = []
        for r in results:
            key = r["text"][:100]
            if key not in seen:
                seen.add(key)
                unique_results.append(r)

        # 2. Format code context with citations
        code_context_parts = []
        for r in unique_results[:15]:
            citation = format_citation(r["file_path"], r["line_start"], r["line_end"])
            code_context_parts.append(
                f"### {citation}\n```\n{r['text'][:800]}\n```"
            )
        code_context = "\n\n".join(code_context_parts)

        # 3. Get graph context for source files
        graph_nodes = []
        for sf in section.source_files:
            entities = self._graph.get_file_entities(sf)
            for e in entities[:10]:
                graph_nodes.append(
                    f"- {e['kind']}: {e['name']} ({sf}:{e.get('line_start', '?')})"
                )
        graph_context = "\n".join(graph_nodes) if graph_nodes else "No graph data available"

        source_files_str = "\n".join(
            f"- {sf}" for sf in section.source_files
        )

        # 4. Generate page content
        prompt = PAGE_GENERATION_PROMPT.format(
            repo_name=self._repo_name,
            section_number=section.number,
            section_title=section.title,
            section_description=section.description,
            source_files=source_files_str,
            code_context=code_context,
            graph_context=graph_context,
        )
        resp = await self._llm.complete(prompt, max_tokens=6000, temperature=0.15)
        content = resp.text

        # 5. Validate and fix citations
        content, verifications = self._citation_verifier.extract_and_verify(content)
        total_cites = len(verifications)
        valid_cites = sum(1 for v in verifications if v.is_valid)
        if total_cites > 0:
            logger.info(
                f"Section {section.number}: {valid_cites}/{total_cites} citations valid"
            )

        # 6. Validate Mermaid diagrams
        mermaid_blocks = extract_mermaid_blocks(content)
        validated_blocks = []
        valid_mermaid = 0
        for block in mermaid_blocks:
            result = self._mermaid_validator.validate(block)
            validated_blocks.append(result.sanitized)
            if result.is_valid:
                valid_mermaid += 1
        if mermaid_blocks:
            content = replace_mermaid_blocks(content, validated_blocks)

        return WikiPage(
            section=section,
            content=content,
            citation_count=total_cites,
            valid_citations=valid_cites,
            mermaid_count=len(mermaid_blocks),
            valid_mermaid=valid_mermaid,
        )
