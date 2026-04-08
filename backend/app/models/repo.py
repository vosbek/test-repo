from pydantic import BaseModel
from enum import Enum


class RepoRequest(BaseModel):
    repo_url: str
    token: str = ""


class JobStatusEnum(str, Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class JobResponse(BaseModel):
    job_id: str
    status: JobStatusEnum
    progress: int = 0
    progress_step: str = ""
    error: str | None = None
