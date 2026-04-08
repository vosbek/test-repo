import anthropic
from typing import AsyncIterator
from app.llm.base import LLMClient, LLMResponse
from app.config import settings


class AnthropicClient(LLMClient):
    def __init__(self, api_key: str | None = None):
        self._client = anthropic.AsyncAnthropic(
            api_key=api_key or settings.anthropic_api_key
        )
        self._model = settings.anthropic_model

    async def complete(self, prompt: str, system: str = "", max_tokens: int = 4096, temperature: float = 0.2) -> LLMResponse:
        msg = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system or "You are a helpful technical documentation expert.",
            messages=[{"role": "user", "content": prompt}],
        )
        return LLMResponse(
            text=msg.content[0].text,
            input_tokens=msg.usage.input_tokens,
            output_tokens=msg.usage.output_tokens,
        )

    async def stream(self, prompt: str, system: str = "", max_tokens: int = 4096) -> AsyncIterator[str]:
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=max_tokens,
            system=system or "You are a helpful technical documentation expert.",
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            async for text in stream.text_stream:
                yield text
