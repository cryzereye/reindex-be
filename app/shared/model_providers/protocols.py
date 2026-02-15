from typing import Protocol

from app.shared.bedrock.schemas import LLMRequest, LLMResponse


class EmbeddingService(Protocol):
    """Protocol for embedding services (Bedrock, OpenRouter, etc.)."""

    async def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        ...

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts; returns list of embeddings in same order as input."""
        ...


class LLMService(Protocol):
    """Protocol for LLM services (Bedrock, OpenRouter, etc.)."""

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate text from the given request."""
        ...
