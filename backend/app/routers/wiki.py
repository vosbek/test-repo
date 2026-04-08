import json
from fastapi import APIRouter, HTTPException
from app.db.store import find_job_by_repo

router = APIRouter()


@router.get("/wiki/{owner}/{repo}")
async def get_wiki(owner: str, repo: str):
    job = await find_job_by_repo(owner, repo)
    if not job or not job.get("wiki_json"):
        raise HTTPException(404, "Wiki not found. Submit repo first.")
    return json.loads(job["wiki_json"])


@router.get("/wiki/{owner}/{repo}/page/{slug}")
async def get_wiki_page(owner: str, repo: str, slug: str):
    job = await find_job_by_repo(owner, repo)
    if not job or not job.get("wiki_json"):
        raise HTTPException(404, "Wiki not found")
    wiki = json.loads(job["wiki_json"])
    page = next((p for p in wiki["pages"] if p["slug"] == slug), None)
    if not page:
        raise HTTPException(404, f"Page '{slug}' not found")
    return page


@router.get("/wiki/{owner}/{repo}/graph")
async def get_knowledge_graph(owner: str, repo: str):
    job = await find_job_by_repo(owner, repo)
    if not job or not job.get("graph_json"):
        raise HTTPException(404, "Graph not found")
    return json.loads(job["graph_json"])
