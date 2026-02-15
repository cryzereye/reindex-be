import json
from io import BytesIO
from unittest.mock import MagicMock

import pytest

from app.shared.bedrock.embedding_service import BedrockEmbeddingService


def _make_embedding_response(embedding: list[float]) -> dict:
    body = json.dumps({"embedding": embedding}).encode()
    return {"body": BytesIO(body)}


class TestBedrockEmbeddingService:
    def test_build_titan_request(self) -> None:
        client = MagicMock()
        service = BedrockEmbeddingService(client, "amazon.titan-embed-text-v2:0", dimension=1024)

        body = service._build_request_body("Hello world")
        assert body["inputText"] == "Hello world"
        assert body["dimensions"] == 1024

    def test_build_cohere_request(self) -> None:
        client = MagicMock()
        service = BedrockEmbeddingService(client, "cohere.embed-multilingual-v3", dimension=1024)

        body = service._build_request_body("Hello world")
        assert body["texts"] == ["Hello world"]
        assert body["input_type"] == "search_document"

    def test_parse_response_embedding(self) -> None:
        client = MagicMock()
        service = BedrockEmbeddingService(client, "amazon.titan-embed-text-v2:0")

        embedding = [0.1, 0.2, 0.3]
        result = service._parse_response({"embedding": embedding})
        assert result == embedding

    def test_parse_response_embeddings(self) -> None:
        client = MagicMock()
        service = BedrockEmbeddingService(client, "cohere.embed-multilingual-v3")

        embedding = [0.1, 0.2, 0.3]
        result = service._parse_response({"embeddings": [embedding]})
        assert result == embedding

    @pytest.mark.asyncio
    async def test_embed_text(self) -> None:
        embedding = [0.1] * 1024
        client = MagicMock()
        client.invoke_model.return_value = _make_embedding_response(embedding)

        service = BedrockEmbeddingService(client, "amazon.titan-embed-text-v2:0", dimension=1024)
        result = await service.embed_text("Hello")

        assert result == embedding
        client.invoke_model.assert_called_once()

    @pytest.mark.asyncio
    async def test_embed_batch(self) -> None:
        embedding = [0.1] * 1024
        client = MagicMock()
        client.invoke_model.return_value = _make_embedding_response(embedding)

        service = BedrockEmbeddingService(client, "amazon.titan-embed-text-v2:0", dimension=1024)
        results = await service.embed_batch(["Hello", "World"])

        assert len(results) == 2
        assert all(len(r) == 1024 for r in results)

    @pytest.mark.asyncio
    async def test_embed_batch_empty(self) -> None:
        client = MagicMock()
        service = BedrockEmbeddingService(client, "amazon.titan-embed-text-v2:0")
        results = await service.embed_batch([])
        assert results == []
