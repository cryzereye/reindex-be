from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.shared.openrouter.embedding_service import OpenRouterEmbeddingService


def _make_embedding_response(embedding: list[float]) -> httpx.Response:
    body = {"data": [{"embedding": embedding}]}
    return httpx.Response(200, json=body)


class TestOpenRouterEmbeddingService:
    @pytest.mark.asyncio
    async def test_embed_text(self) -> None:
        embedding = [0.1] * 256
        client = AsyncMock(spec=httpx.AsyncClient)
        client.post = AsyncMock(return_value=_make_embedding_response(embedding))

        service = OpenRouterEmbeddingService(client, "openai/text-embedding-3-small")
        result = await service.embed_text("Hello world")

        assert result == embedding
        client.post.assert_called_once()
        call_args = client.post.call_args
        assert call_args[0][0] == "/embeddings"
        assert call_args[1]["json"]["model"] == "openai/text-embedding-3-small"
        assert call_args[1]["json"]["input"] == "Hello world"

    @pytest.mark.asyncio
    async def test_embed_text_with_dimension(self) -> None:
        embedding = [0.1] * 128
        client = AsyncMock(spec=httpx.AsyncClient)
        client.post = AsyncMock(return_value=_make_embedding_response(embedding))

        service = OpenRouterEmbeddingService(client, "openai/text-embedding-3-small", dimension=128)
        result = await service.embed_text("Hello")

        assert result == embedding
        assert client.post.call_args[1]["json"].get("dimensions") == 128

    @pytest.mark.asyncio
    async def test_embed_batch(self) -> None:
        embeddings = [[0.1] * 256, [0.2] * 256]
        client = AsyncMock(spec=httpx.AsyncClient)
        client.post = AsyncMock(
            return_value=httpx.Response(
                200,
                json={"data": [{"embedding": e} for e in embeddings]},
            )
        )

        service = OpenRouterEmbeddingService(client, "openai/text-embedding-3-small")
        results = await service.embed_batch(["Hello", "World"])

        assert len(results) == 2
        assert results[0] == embeddings[0]
        assert results[1] == embeddings[1]
        client.post.assert_called_once()
        assert client.post.call_args[1]["json"]["input"] == ["Hello", "World"]

    @pytest.mark.asyncio
    async def test_embed_batch_empty(self) -> None:
        client = MagicMock(spec=httpx.AsyncClient)
        service = OpenRouterEmbeddingService(client, "openai/text-embedding-3-small")
        results = await service.embed_batch([])
        assert results == []
        client.post.assert_not_called()
