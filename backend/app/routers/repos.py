from fastapi import APIRouter, HTTPException
from app.models.repo import RepoRequest, JobResponse
from app.db.store import get_job, find_job_by_repo
from app.jobs.pipeline import start_wiki_job
from app.services.ingestion.cloner import parse_repo_url

router = APIRouter()


@router.post("/repos", response_model=JobResponse)
async def create_repo_job(req: RepoRequest):
    try:
        owner, repo_name, _ = parse_repo_url(req.repo_url)
    except ValueError as e:
        raise HTTPException(400, str(e))

    # Check for existing completed job
    existing = await find_job_by_repo(owner, repo_name)
    if existing:
        return JobResponse(
            job_id=existing["id"],
            status=existing["status"],
            progress=existing["progress"],
        )

    job_id = start_wiki_job(req.repo_url, req.token)
    return JobResponse(job_id=job_id, status="pending", progress=0)


@router.get("/repos/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return JobResponse(
        job_id=job["id"],
        status=job["status"],
        progress=job["progress"],
        progress_step=job["progress_step"] or "",
        error=job.get("error"),
    )
