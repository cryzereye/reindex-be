import json
import time

import structlog
from botocore.exceptions import ClientError

from app.exceptions import ExternalServiceError
from app.shared.bedrock.schemas import LLMRequest, LLMResponse

logger = structlog.get_logger()

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2.0


class BedrockLLMService:
    def __init__(self, client: object, model_id: str) -> None:
        self.client = client
        self.model_id = model_id

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate text using AWS Bedrock. Supports Claude and other models."""
        import asyncio

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._invoke, request)

    def _invoke(self, request: LLMRequest) -> LLMResponse:
        body = self._build_request_body(request)

        for attempt in range(MAX_RETRIES):
            try:
                start = time.monotonic()
                response = self.client.invoke_model(
                    modelId=self.model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=json.dumps(body),
                )
                latency_ms = (time.monotonic() - start) * 1000
                result = json.loads(response["body"].read())
                return self._parse_response(result, latency_ms)

            except ClientError as e:
                error_code = e.response["Error"]["Code"]
                if error_code == "ThrottlingException" and attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE ** attempt
                    logger.warning("bedrock_throttled", attempt=attempt, wait_seconds=wait)
                    time.sleep(wait)
                    continue
                logger.error("bedrock_llm_error", error=str(e), model_id=self.model_id)
                raise ExternalServiceError(f"Bedrock LLM error: {e}") from e
            except Exception as e:
                logger.error("bedrock_llm_unexpected_error", error=str(e))
                raise ExternalServiceError(f"Bedrock LLM error: {e}") from e

        raise ExternalServiceError("Bedrock LLM: max retries exceeded")

    def _build_request_body(self, request: LLMRequest) -> dict:
        """Build request body — supports Claude (Messages API) and generic models."""
        if "anthropic" in self.model_id or "claude" in self.model_id:
            body: dict = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
                "messages": [{"role": "user", "content": request.prompt}],
            }
            if request.system_prompt:
                body["system"] = request.system_prompt
            return body

        # Generic Bedrock model format
        return {
            "inputText": request.prompt,
            "textGenerationConfig": {
                "maxTokenCount": request.max_tokens,
                "temperature": request.temperature,
            },
        }

    def _parse_response(self, result: dict, latency_ms: float) -> LLMResponse:
        """Parse response — handles Claude and generic formats."""
        if "content" in result:
            # Claude Messages API response
            text = result["content"][0]["text"]
            usage = result.get("usage", {})
            return LLMResponse(
                text=text,
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
                latency_ms=latency_ms,
            )

        if "results" in result:
            # Titan / generic response
            return LLMResponse(
                text=result["results"][0]["outputText"],
                latency_ms=latency_ms,
            )

        # Fallback: try common response shapes
        for key in ("completion", "generated_text", "output"):
            if key in result:
                return LLMResponse(text=result[key], latency_ms=latency_ms)

        raise ExternalServiceError(f"Unexpected Bedrock response format: {list(result.keys())}")
