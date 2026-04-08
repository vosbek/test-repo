import json
import asyncio
import queue
import threading
import boto3
import botocore.exceptions
from typing import AsyncIterator
from app.llm.base import LLMClient, EmbeddingClient, LLMResponse
from app.config import settings
import logging

logger = logging.getLogger(__name__)


def _make_boto3_client(service: str):
    kwargs = dict(service_name=service, region_name=settings.aws_region)
    if settings.aws_access_key_id:
        kwargs["aws_access_key_id"] = settings.aws_access_key_id
    if settings.aws_secret_access_key:
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
    return boto3.client(**kwargs)


class BedrockClient(LLMClient):
    def __init__(self):
        self._bedrock = _make_boto3_client("bedrock-runtime")
        self._model_id = settings.bedrock_model_id

    def _build_body(self, prompt: str, system: str, max_tokens: int, temperature: float) -> str:
        return json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system or "You are a helpful technical documentation expert.",
            "messages": [{"role": "user", "content": prompt}],
        })

    async def complete(self, prompt: str, system: str = "", max_tokens: int = 4096, temperature: float = 0.2) -> LLMResponse:
        body = self._build_body(prompt, system, max_tokens, temperature)
        loop = asyncio.get_running_loop()
        try:
            response = await loop.run_in_executor(
                None,
                lambda: self._bedrock.invoke_model(
                    modelId=self._model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=body,
                )
            )
        except botocore.exceptions.ClientError as e:
            code = e.response["Error"]["Code"]
            logger.error(f"Bedrock ClientError ({code}): {e}")
            raise RuntimeError(f"Bedrock error ({code}): {e}") from e
        result = json.loads(response["body"].read())
        return LLMResponse(
            text=result["content"][0]["text"],
            input_tokens=result["usage"]["input_tokens"],
            output_tokens=result["usage"]["output_tokens"],
        )

    async def stream(self, prompt: str, system: str = "", max_tokens: int = 4096) -> AsyncIterator[str]:
        """Stream tokens from Bedrock. Consumes the response body in a thread to avoid blocking."""
        body = self._build_body(prompt, system, max_tokens, 0.2)
        loop = asyncio.get_running_loop()
        token_queue: queue.Queue = queue.Queue()
        _SENTINEL = object()

        def _consume():
            try:
                resp = self._bedrock.invoke_model_with_response_stream(
                    modelId=self._model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=body,
                )
                for event in resp["body"]:
                    chunk = json.loads(event["chunk"]["bytes"])
                    if chunk.get("type") == "content_block_delta":
                        text = chunk["delta"].get("text", "")
                        if text:
                            token_queue.put(text)
            except botocore.exceptions.ClientError as e:
                token_queue.put(e)
            finally:
                token_queue.put(_SENTINEL)

        thread = threading.Thread(target=_consume, daemon=True)
        thread.start()

        while True:
            item = await loop.run_in_executor(None, token_queue.get)
            if item is _SENTINEL:
                break
            if isinstance(item, Exception):
                raise RuntimeError(f"Bedrock stream error: {item}") from item
            yield item


class BedrockEmbeddingClient(EmbeddingClient):
    def __init__(self):
        self._bedrock = _make_boto3_client("bedrock-runtime")
        self._model_id = settings.bedrock_embedding_model_id

    async def embed(self, text: str) -> list[float]:
        loop = asyncio.get_running_loop()
        body = json.dumps({"inputText": text[:8000]})
        try:
            response = await loop.run_in_executor(
                None,
                lambda: self._bedrock.invoke_model(
                    modelId=self._model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=body,
                )
            )
        except botocore.exceptions.ClientError as e:
            code = e.response["Error"]["Code"]
            raise RuntimeError(f"Bedrock embedding error ({code})") from e
        result = json.loads(response["body"].read())
        return result["embedding"]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return list(await asyncio.gather(*[self.embed(t) for t in texts]))
