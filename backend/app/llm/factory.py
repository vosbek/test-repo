from functools import lru_cache
from app.llm.base import LLMClient, EmbeddingClient
from app.config import settings


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient:
    if settings.llm_provider == "bedrock":
        from app.llm.bedrock_client import BedrockClient
        return BedrockClient()
    from app.llm.anthropic_client import AnthropicClient
    return AnthropicClient()


@lru_cache(maxsize=1)
def get_embedding_client() -> EmbeddingClient:
    if settings.embedding_provider == "bedrock":
        from app.llm.bedrock_client import BedrockEmbeddingClient
        return BedrockEmbeddingClient()
    if settings.embedding_provider == "openai":
        from app.llm.openai_embeddings import OpenAIEmbeddingClient
        return OpenAIEmbeddingClient()
    raise ValueError(
        f"Unsupported embedding_provider: '{settings.embedding_provider}'. "
        "Valid values: 'bedrock', 'openai'. "
        "Set EMBEDDING_PROVIDER in your .env file."
    )
