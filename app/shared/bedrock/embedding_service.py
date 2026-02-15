import asyncio
import json
import time

import structlog
from botocore.exceptions import ClientError

from app.exceptions import ExternalServiceError
from app.shared.bedrock.schemas import EmbeddingResponse

logger = structlog.get_logger()

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2.0
BATCH_SUB_SIZE = 10  # Sub-batch size for parallel embedding


class BedrockEmbeddingService:
    def __init__(self, client: object, model_id: str, dimension: int = 1024) -> None:
        self.client = client
        self.model_id = model_id
        self.dimension = dimension

    async def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(None, self._invoke_embedding, text)
        return response.embedding

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts in parallel using TaskGroup.

        Splits into sub-batches and processes concurrently for throughput.
        """
        if not texts:
            return []

        # Split into sub-batches
        sub_batches = [
            texts[i : i + BATCH_SUB_SIZE]
            for i in range(0, len(texts), BATCH_SUB_SIZE)
        ]

        all_embeddings: list[list[list[float]]] = [[] for _ in sub_batches]

        async with asyncio.TaskGroup() as tg:
            for idx, batch in enumerate(sub_batches):
                tg.create_task(self._embed_sub_batch(batch, all_embeddings, idx))

        # Flatten results in order
        results: list[list[float]] = []
        for batch_result in all_embeddings:
            results.extend(batch_result)

        return results

    async def _embed_sub_batch(
        self,
        texts: list[str],
        results_container: list[list[list[float]]],
        index: int,
    ) -> None:
        """Embed a sub-batch of texts."""
        loop = asyncio.get_running_loop()
        embeddings = []
        for text in texts:
            response = await loop.run_in_executor(None, self._invoke_embedding, text)
            embeddings.append(response.embedding)
        results_container[index] = embeddings

    def _invoke_embedding(self, text: str) -> EmbeddingResponse:
        body = self._build_request_body(text)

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
                embedding = self._parse_response(result)

                logger.debug(
                    "embedding_generated",
                    model_id=self.model_id,
                    dimension=len(embedding),
                    latency_ms=round(latency_ms, 2),
                )
                return EmbeddingResponse(embedding=embedding, dimension=len(embedding))

            except ClientError as e:
                error_code = e.response["Error"]["Code"]
                if error_code == "ThrottlingException" and attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE ** attempt
                    logger.warning("bedrock_embedding_throttled", attempt=attempt, wait_seconds=wait)
                    time.sleep(wait)
                    continue
                raise ExternalServiceError(f"Bedrock embedding error: {e}") from e
            except ExternalServiceError:
                raise
            except Exception as e:
                raise ExternalServiceError(f"Bedrock embedding error: {e}") from e

        raise ExternalServiceError("Bedrock embedding: max retries exceeded")

    def _build_request_body(self, text: str) -> dict:
        """Build request body for various embedding models."""
        if "titan" in self.model_id.lower():
            return {"inputText": text, "dimensions": self.dimension}

        if "cohere" in self.model_id.lower():
            return {"texts": [text], "input_type": "search_document"}

        # Generic fallback
        return {"inputText": text}

    def _parse_response(self, result: dict) -> list[float]:
        """Parse embedding from response."""
        if "embedding" in result:
            return result["embedding"]

        if "embeddings" in result:
            return result["embeddings"][0]

        raise ExternalServiceError(f"Unexpected embedding response format: {list(result.keys())}")
