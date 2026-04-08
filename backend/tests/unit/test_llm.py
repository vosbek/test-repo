import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.llm.base import LLMResponse


def test_factory_returns_anthropic_when_configured(monkeypatch):
    monkeypatch.setattr("app.llm.factory.settings.llm_provider", "anthropic")
    # Clear lru_cache
    from app.llm import factory
    factory.get_llm_client.cache_clear()
    from app.llm.anthropic_client import AnthropicClient
    with patch("app.llm.anthropic_client.anthropic.AsyncAnthropic"):
        client = factory.get_llm_client()
    assert isinstance(client, AnthropicClient)
    factory.get_llm_client.cache_clear()


def test_factory_returns_bedrock_when_configured(monkeypatch):
    monkeypatch.setattr("app.llm.factory.settings.llm_provider", "bedrock")
    from app.llm import factory
    factory.get_llm_client.cache_clear()
    with patch("app.llm.bedrock_client.boto3.client"):
        from app.llm.bedrock_client import BedrockClient
        client = factory.get_llm_client()
    assert isinstance(client, BedrockClient)
    factory.get_llm_client.cache_clear()


@pytest.mark.asyncio
async def test_anthropic_client_complete():
    with patch("app.llm.anthropic_client.anthropic.AsyncAnthropic") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance
        mock_instance.messages.create = AsyncMock(return_value=MagicMock(
            content=[MagicMock(text="hello world")],
            usage=MagicMock(input_tokens=10, output_tokens=5),
        ))
        from app.llm.anthropic_client import AnthropicClient
        client = AnthropicClient(api_key="test-key")
        resp = await client.complete("Say hello")
        assert resp.text == "hello world"
        assert resp.input_tokens == 10
        assert resp.output_tokens == 5
        assert isinstance(resp, LLMResponse)


@pytest.mark.asyncio
async def test_anthropic_client_stream():
    async def fake_text_stream():
        for chunk in ["hello", " ", "world"]:
            yield chunk

    with patch("app.llm.anthropic_client.anthropic.AsyncAnthropic") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance
        mock_stream = MagicMock()
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)
        mock_stream.text_stream = fake_text_stream()
        mock_instance.messages.stream.return_value = mock_stream

        from app.llm.anthropic_client import AnthropicClient
        client = AnthropicClient(api_key="test-key")
        chunks = []
        async for chunk in client.stream("hello"):
            chunks.append(chunk)
        assert "".join(chunks) == "hello world"


@pytest.mark.asyncio
async def test_bedrock_client_complete():
    import json
    mock_response_body = json.dumps({
        "content": [{"text": "bedrock response"}],
        "usage": {"input_tokens": 20, "output_tokens": 8},
    }).encode()

    with patch("app.llm.bedrock_client.boto3.client") as mock_boto:
        mock_bedrock = MagicMock()
        mock_boto.return_value = mock_bedrock
        mock_bedrock.invoke_model.return_value = {
            "body": MagicMock(read=MagicMock(return_value=mock_response_body))
        }
        from app.llm.bedrock_client import BedrockClient
        client = BedrockClient()
        resp = await client.complete("test prompt")
        assert resp.text == "bedrock response"
        assert resp.input_tokens == 20


@pytest.mark.asyncio
async def test_bedrock_embedding_returns_vector():
    import json
    mock_embedding = [0.1, 0.2, 0.3] * 512  # 1536-dim vector
    mock_body = json.dumps({"embedding": mock_embedding}).encode()

    with patch("app.llm.bedrock_client.boto3.client") as mock_boto:
        mock_bedrock = MagicMock()
        mock_boto.return_value = mock_bedrock
        mock_bedrock.invoke_model.return_value = {
            "body": MagicMock(read=MagicMock(return_value=mock_body))
        }
        from app.llm.bedrock_client import BedrockEmbeddingClient
        client = BedrockEmbeddingClient()
        vector = await client.embed("test text")
        assert isinstance(vector, list)
        assert len(vector) == 1536
        assert all(isinstance(x, float) for x in vector)


@pytest.mark.asyncio
async def test_bedrock_embed_batch():
    import json
    mock_embedding = [0.1] * 1536
    mock_body = json.dumps({"embedding": mock_embedding}).encode()

    with patch("app.llm.bedrock_client.boto3.client") as mock_boto:
        mock_bedrock = MagicMock()
        mock_boto.return_value = mock_bedrock
        mock_bedrock.invoke_model.return_value = {
            "body": MagicMock(read=MagicMock(return_value=mock_body))
        }
        from app.llm.bedrock_client import BedrockEmbeddingClient
        client = BedrockEmbeddingClient()
        vectors = await client.embed_batch(["text1", "text2", "text3"])
        assert len(vectors) == 3
        assert all(len(v) == 1536 for v in vectors)
