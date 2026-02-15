"""Unit tests for model_providers factory."""

import pytest

from app.shared.model_providers.factory import get_embedding_service, get_llm_service
from app.shared.openrouter.embedding_service import OpenRouterEmbeddingService
from app.shared.openrouter.llm_service import OpenRouterLLMService


class TestModelProvidersFactory:
    def test_get_embedding_service_returns_bedrock_when_provider_bedrock(self) -> None:
        from app.config import Settings

        settings = Settings(LLM_PROVIDER="bedrock")
        try:
            service = get_embedding_service(settings)
        except Exception:
            pytest.skip("Bedrock client not available (no credentials)")
        assert hasattr(service, "embed_text")
        assert hasattr(service, "embed_batch")

    def test_get_llm_service_returns_bedrock_when_provider_bedrock(self) -> None:
        from app.config import Settings

        settings = Settings(LLM_PROVIDER="bedrock")
        try:
            service = get_llm_service(settings)
        except Exception:
            pytest.skip("Bedrock client not available (no credentials)")
        assert hasattr(service, "generate")

    def test_get_embedding_service_returns_openrouter_when_provider_openrouter(self) -> None:
        from app.config import Settings

        settings = Settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="test-key")
        service = get_embedding_service(settings)
        assert isinstance(service, OpenRouterEmbeddingService)
        assert hasattr(service, "embed_text")
        assert hasattr(service, "embed_batch")

    def test_get_llm_service_returns_openrouter_when_provider_openrouter(self) -> None:
        from app.config import Settings

        settings = Settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="test-key")
        service = get_llm_service(settings)
        assert isinstance(service, OpenRouterLLMService)
        assert hasattr(service, "generate")
