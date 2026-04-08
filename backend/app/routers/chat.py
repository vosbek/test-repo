import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.models.chat import ChatRequest
from app.db.store import find_job_by_repo
from app.llm.factory import get_llm_client, get_embedding_client
from app.config import settings

router = APIRouter()


@router.post("/chat")
async def chat_stream(req: ChatRequest):
    job = await find_job_by_repo(req.owner, req.repo)
    if not job:
        raise HTTPException(404, "Repository not indexed yet")

    from app.services.vectorstore.chroma import VectorStore
    collection_name = f"{req.owner}_{req.repo}"
    store = VectorStore(settings.chroma_persist_dir, collection_name)

    embedder = get_embedding_client()
    query_vec = await embedder.embed(req.message)
    results = store.search(query_vec, top_k=8)

    context = "\n\n".join(
        f"[{r['file_path']}:{r['line_start']}-{r['line_end']}]\n{r['text']}"
        for r in results
    )

    wiki_data = json.loads(job["wiki_json"]) if job.get("wiki_json") else {}
    wiki_summary = wiki_data.get("summary", "")

    system = f"""You are an expert on the {req.owner}/{req.repo} codebase.
Repository summary: {wiki_summary}

Answer questions accurately based ONLY on the provided code context.
Always cite sources using [file.py:LINE_START-LINE_END]() format.
If you cannot answer from context, say so clearly."""

    history_text = "\n".join(
        f"{m.role.title()}: {m.content}" for m in req.history[-6:]
    )
    prompt = f"{history_text}\n\nContext:\n{context}\n\nQuestion: {req.message}"

    llm = get_llm_client()

    async def generate():
        async for chunk in llm.stream(prompt, system=system):
            yield f"data: {json.dumps({'text': chunk})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
