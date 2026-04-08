import asyncio
from app.llm.base import EmbeddingClient
from app.config import settings


class OpenAIEmbeddingClient(EmbeddingClient):
    def __init__(self):
        import openai
        self._client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self._model = "text-embedding-3-small"

    async def embed(self, text: str) -> list[float]:
        resp = await self._client.embeddings.create(
            model=self._model,
            input=text[:8000],
        )
        return resp.data[0].embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        resp = await self._client.embeddings.create(
            model=self._model,
            input=[t[:8000] for t in texts],
        )
        return [d.embedding for d in resp.data]
