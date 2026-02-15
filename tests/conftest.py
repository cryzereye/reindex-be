from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.dependencies import get_app_settings, get_db
from app.main import create_app
from app.shared.database.base_model import Base


@pytest.fixture
def settings() -> Settings:
    return get_settings()


@pytest.fixture
def mock_bedrock_client() -> MagicMock:
    """Mock boto3 bedrock-runtime client."""
    client = MagicMock()
    return client


@pytest.fixture
def mock_llm_service() -> AsyncMock:
    """Mock BedrockLLMService."""
    from app.shared.bedrock.schemas import LLMResponse

    service = AsyncMock()
    service.generate.return_value = LLMResponse(
        text="This is a test response.",
        input_tokens=10,
        output_tokens=20,
        latency_ms=100.0,
    )
    return service


@pytest.fixture
def mock_embedding_service() -> AsyncMock:
    """Mock BedrockEmbeddingService."""
    service = AsyncMock()
    service.embed_text.return_value = [0.1] * 1024
    service.embed_batch.return_value = [[0.1] * 1024]
    return service


@pytest.fixture
def app() -> FastAPI:
    return create_app()


@pytest.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
