"""Full analysis pipeline: clone → scan → chunk → embed → graph."""
import asyncio
import logging
from pathlib import Path
from dataclasses import dataclass
from app.config import settings
from app.services.ingestion.cloner import clone_repo
from app.services.ingestion.scanner import FileScanner, CodeFile
from app.services.ingestion.chunker import SemanticChunker, Chunk
from app.services.analysis.ast_parser import ASTParser
from app.services.analysis.extractor import EntityExtractor
from app.services.analysis.graph import KnowledgeGraphBuilder, KnowledgeGraph
from app.services.vectorstore.chroma import VectorStore
from app.llm.factory import get_embedding_client

logger = logging.getLogger(__name__)

BATCH_SIZE = 20


@dataclass
class AnalysisResult:
    repo_path: str
    owner: str
    repo_name: str
    files: list[CodeFile]
    knowledge_graph: KnowledgeGraph
    vector_store: VectorStore
    total_chunks: int


async def run_analysis_pipeline(
    repo_url: str,
    token: str = "",
    progress_callback=None,
) -> AnalysisResult:
    """Run the full analysis pipeline for a repo."""

    async def report(step: str, pct: int):
        if progress_callback:
            await progress_callback(step, pct)
        logger.info(f"[{pct}%] {step}")

    # 1. Clone
    await report("Cloning repository", 5)
    repo_path = clone_repo(repo_url, settings.repos_dir, token)
    parts = repo_url.rstrip("/").split("/")
    owner, repo_name = parts[-2], parts[-1].removesuffix(".git")

    # 2. Scan files
    await report("Scanning files", 15)
    scanner = FileScanner(repo_path)
    files = scanner.scan()
    logger.info(f"Found {len(files)} files")

    # 3. Chunk files
    await report("Chunking code", 25)
    chunker = SemanticChunker(max_tokens=400)
    all_chunks: list[Chunk] = []
    for f in files:
        try:
            text = Path(f.abs_path).read_text(encoding="utf-8", errors="ignore")
            chunks = chunker.chunk_text(text, f.path, f.language)
            all_chunks.extend(chunks)
        except Exception as e:
            logger.warning(f"Chunking failed for {f.path}: {e}")

    logger.info(f"Total chunks: {len(all_chunks)}")

    # 4. AST extraction
    await report("Extracting code entities (AST)", 40)
    extractor = EntityExtractor()
    file_entities = []
    for f in files:
        if f.language in ("python", "javascript", "typescript", "java", "go", "rust"):
            try:
                text = Path(f.abs_path).read_text(encoding="utf-8", errors="ignore")
                entities = extractor.extract(text, f.path, f.language)
                if entities:
                    file_entities.append((f.path, entities))
            except Exception as e:
                logger.warning(f"AST extraction failed for {f.path}: {e}")

    # 5. Build knowledge graph
    await report("Building knowledge graph", 55)
    builder = KnowledgeGraphBuilder()
    graph = builder.build(file_entities)
    logger.info(f"Graph: {graph.node_count()} nodes, {graph.edge_count()} edges")

    # 6. Embed chunks
    await report("Embedding code chunks", 65)
    embedder = get_embedding_client()
    collection_name = f"{owner}_{repo_name}"
    store = VectorStore(settings.chroma_persist_dir, collection_name)

    if store.count() == 0:
        chunk_batches = [all_chunks[i:i+BATCH_SIZE] for i in range(0, len(all_chunks), BATCH_SIZE)]
        for batch in chunk_batches:
            texts = [c.text for c in batch]
            vectors = await embedder.embed_batch(texts)
            store.upsert(batch, vectors)
        logger.info(f"Embedded {store.count()} chunks")
    else:
        logger.info(f"Using cached embeddings ({store.count()} chunks)")

    await report("Analysis complete", 100)

    return AnalysisResult(
        repo_path=repo_path,
        owner=owner,
        repo_name=repo_name,
        files=files,
        knowledge_graph=graph,
        vector_store=store,
        total_chunks=len(all_chunks),
    )
