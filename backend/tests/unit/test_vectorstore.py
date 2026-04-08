import pytest
from unittest.mock import AsyncMock, patch
from app.services.vectorstore.chroma import VectorStore
from app.services.ingestion.chunker import Chunk


@pytest.fixture
def store(tmp_path):
    return VectorStore(persist_dir=str(tmp_path / "chroma"), collection_name="test")


@pytest.fixture
def sample_chunks():
    return [
        Chunk(text="def hello(): pass", file_path="app.py", line_start=1, line_end=1, language="python", token_count=10),
        Chunk(text="class UserService: pass", file_path="services.py", line_start=1, line_end=1, language="python", token_count=12),
    ]


def test_store_upsert_and_count(store, sample_chunks):
    vectors = [[0.1] * 1536, [0.2] * 1536]
    store.upsert(sample_chunks, vectors)
    assert store.count() == 2


def test_store_search_returns_results(store, sample_chunks):
    vectors = [[0.1] * 1536, [0.2] * 1536]
    store.upsert(sample_chunks, vectors)
    query_vec = [0.1] * 1536
    results = store.search(query_vec, top_k=2)
    assert len(results) >= 1
    assert "text" in results[0]
    assert "file_path" in results[0]
    assert "line_start" in results[0]


def test_store_search_includes_metadata(store, sample_chunks):
    vectors = [[0.1] * 1536, [0.9] * 1536]
    store.upsert(sample_chunks, vectors)
    results = store.search([0.9] * 1536, top_k=1)
    assert results[0]["file_path"] in ("app.py", "services.py")
