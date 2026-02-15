from app.config import Settings
from app.shared.bedrock.client import get_bedrock_client
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.model_providers.protocols import EmbeddingService, LLMService
from app.shared.openrouter.client import get_openrouter_client
from app.shared.openrouter.embedding_service import OpenRouterEmbeddingService
from app.shared.openrouter.llm_service import OpenRouterLLMService


def get_embedding_service(settings: Settings) -> EmbeddingService:
    """Return the configured embedding service (Bedrock or OpenRouter)."""
    if settings.LLM_PROVIDER == "openrouter":
        client = get_openrouter_client()
        return OpenRouterEmbeddingService(
            client,
            settings.OPENROUTER_EMBEDDING_MODEL,
            settings.OPENROUTER_EMBEDDING_DIMENSION,
        )
    bedrock_client = get_bedrock_client()
    return BedrockEmbeddingService(
        bedrock_client,
        settings.BEDROCK_EMBEDDING_MODEL_ID,
        settings.BEDROCK_EMBEDDING_DIMENSION,
    )


def get_llm_service(settings: Settings) -> LLMService:
    """Return the configured LLM service (Bedrock or OpenRouter)."""
    if settings.LLM_PROVIDER == "openrouter":
        client = get_openrouter_client()
        return OpenRouterLLMService(client, settings.OPENROUTER_LLM_MODEL)
    bedrock_client = get_bedrock_client()
    return BedrockLLMService(bedrock_client, settings.BEDROCK_LLM_MODEL_ID)
