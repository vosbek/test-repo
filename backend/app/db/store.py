import os
import aiosqlite
from enum import Enum
from datetime import datetime
from pathlib import Path
from app.config import settings


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


async def init_db():
    os.makedirs(Path(settings.db_path).parent, exist_ok=True)
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                repo_url TEXT NOT NULL,
                owner TEXT NOT NULL,
                repo_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                progress INTEGER DEFAULT 0,
                progress_step TEXT DEFAULT '',
                wiki_json TEXT,
                graph_json TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def create_job(job_id: str, repo_url: str, owner: str, repo_name: str):
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO jobs (id, repo_url, owner, repo_name, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
            (job_id, repo_url, owner, repo_name, JobStatus.PENDING, now, now)
        )
        await db.commit()


async def update_job_progress(job_id: str, step: str, pct: int):
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET progress=?, progress_step=?, status=?, updated_at=? WHERE id=?",
            (pct, step, JobStatus.RUNNING, now, job_id)
        )
        await db.commit()


async def complete_job(job_id: str, wiki_json: str, graph_json: str):
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET status=?, wiki_json=?, graph_json=?, progress=100, updated_at=? WHERE id=?",
            (JobStatus.DONE, wiki_json, graph_json, now, job_id)
        )
        await db.commit()


async def fail_job(job_id: str, error: str):
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "UPDATE jobs SET status=?, error=?, updated_at=? WHERE id=?",
            (JobStatus.FAILED, error, now, job_id)
        )
        await db.commit()


async def get_job(job_id: str) -> dict | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def find_job_by_repo(owner: str, repo_name: str) -> dict | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM jobs WHERE owner=? AND repo_name=? AND status=? ORDER BY created_at DESC LIMIT 1",
            (owner, repo_name, JobStatus.DONE)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None
