"""Database store — stub. Full implementation in Task 7."""
import aiosqlite
from app.config import settings


async def init_db():
    """Initialize SQLite database. No-op until Task 7 adds schema."""
    import os
    os.makedirs(settings.data_dir, exist_ok=True)
