import asyncio
import time

import httpx
import structlog

from app.exceptions import ExternalServiceError
from app.shared.bedrock.schemas import LLMRequest, LLMResponse

logger = structlog.get_logger()

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2.0


class OpenRouterLLMService:
    """LLM service using OpenRouter API (OpenAI-style chat completions)."""

    def __init__(self, client: httpx.AsyncClient, model_id: str) -> None:
        self.client = client
        self.model_id = model_id

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate text via OpenRouter chat completions."""
        body = self._build_request_body(request)

        for attempt in range(MAX_RETRIES):
            try:
                start = time.monotonic()
                response = await self.client.post("/chat/completions", json=body)
                latency_ms = (time.monotonic() - start) * 1000

                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < MAX_RETRIES - 1:
                        wait = RETRY_BACKOFF_BASE**attempt
                        logger.warning(
                            "openrouter_llm_throttled_or_error",
                            status=response.status_code,
                            attempt=attempt,
                            wait_seconds=wait,
                        )
                        await asyncio.sleep(wait)
                        continue
                    raise ExternalServiceError(
                        f"OpenRouter LLM error: HTTP {response.status_code} after {MAX_RETRIES} retries"
                    )

                response.raise_for_status()
                result = response.json()
                return self._parse_response(result, latency_ms)

            except httpx.HTTPStatusError as e:
                logger.error("openrouter_llm_error", error=str(e), model_id=self.model_id)
                raise ExternalServiceError(f"OpenRouter LLM error: {e}") from e
            except ExternalServiceError:
                raise

        raise ExternalServiceError("OpenRouter LLM: max retries exceeded")

    def _build_request_body(self, request: LLMRequest) -> dict:
        """Build OpenRouter chat completions request body."""
        messages: list[dict[str, str]] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        return {
            "model": self.model_id,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }

    def _parse_response(self, result: dict, latency_ms: float) -> LLMResponse:
        """Parse OpenAI-style chat completion response."""
        if "choices" not in result or not result["choices"]:
            raise ExternalServiceError(f"Unexpected OpenRouter response: {list(result.keys())}")

        choice = result["choices"][0]
        if "message" not in choice or "content" not in choice["message"]:
            raise ExternalServiceError("OpenRouter response missing choices[0].message.content")

        text = choice["message"]["content"]
        usage = result.get("usage", {})
        input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0))
        output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0))

        return LLMResponse(
            text=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )
