import uuid
import chromadb
from chromadb.config import Settings
from app.services.ingestion.chunker import Chunk


class VectorStore:
    def __init__(self, persist_dir: str, collection_name: str = "chunks"):
        self._client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if not chunks:
            return
        ids = [str(uuid.uuid4()) for _ in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {
                "file_path": c.file_path,
                "line_start": c.line_start,
                "line_end": c.line_end,
                "language": c.language or "",
            }
            for c in chunks
        ]
        self._collection.upsert(
            ids=ids,
            embeddings=vectors,
            documents=documents,
            metadatas=metadatas,
        )

    def search(
        self, query_vector: list[float], top_k: int = 10, where: dict | None = None
    ) -> list[dict]:
        kwargs = dict(
            query_embeddings=[query_vector],
            n_results=min(top_k, self._collection.count() or 1),
            include=["documents", "metadatas", "distances"],
        )
        if where:
            kwargs["where"] = where

        results = self._collection.query(**kwargs)

        output = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i]
            output.append({
                "text": doc,
                "file_path": meta.get("file_path", ""),
                "line_start": meta.get("line_start", 0),
                "line_end": meta.get("line_end", 0),
                "language": meta.get("language", ""),
                "score": 1 - results["distances"][0][i],
            })
        return output

    def count(self) -> int:
        return self._collection.count()

    def delete_collection(self) -> None:
        self._client.delete_collection(self._collection.name)
