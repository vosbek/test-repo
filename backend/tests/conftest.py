import pytest
import os


@pytest.fixture(autouse=True)
async def tmp_db(tmp_path, monkeypatch):
    """Use a temporary SQLite DB for all tests."""
    db_file = str(tmp_path / "test.db")
    monkeypatch.setattr("app.config.settings.db_path", db_file)
    # Also patch chroma persist dir
    monkeypatch.setattr("app.config.settings.chroma_persist_dir", str(tmp_path / "chroma"))

    # Initialize the DB with the patched path so the schema is ready
    from app.db.store import init_db
    await init_db()

    return db_file
