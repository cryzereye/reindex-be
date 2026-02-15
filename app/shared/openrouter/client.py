from functools import lru_cache

import httpx
import structlog

from app.config import get_settings

logger = structlog.get_logger()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_TIMEOUT = 60.0


@lru_cache
def get_openrouter_client() -> httpx.AsyncClient:
    """Return an async HTTP client for OpenRouter API (cached)."""
    settings = get_settings()
    client = httpx.AsyncClient(
        base_url=OPENROUTER_BASE_URL,
        headers={
            "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        timeout=DEFAULT_TIMEOUT,
    )
    logger.info("openrouter_client_initialized", base_url=OPENROUTER_BASE_URL)
    return client
