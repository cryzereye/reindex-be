import asyncio
import time

import httpx
import structlog

from app.exceptions import ExternalServiceError

logger = structlog.get_logger()

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2.0
BATCH_SUB_SIZE = 10


class OpenRouterEmbeddingService:
    """Embedding service using OpenRouter API (OpenAI-style embeddings)."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        model_id: str,
        dimension: int | None = None,
    ) -> None:
        self.client = client
        self.model_id = model_id
        self.dimension = dimension

    async def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        embeddings = await self._request_embeddings([text])
        return embeddings[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts; single batch request when possible, else sub-batches."""
        if not texts:
            return []

        sub_batches = [
            texts[i : i + BATCH_SUB_SIZE]
            for i in range(0, len(texts), BATCH_SUB_SIZE)
        ]
        all_embeddings: list[list[list[float]]] = [[] for _ in sub_batches]

        async with asyncio.TaskGroup() as tg:
            for idx, batch in enumerate(sub_batches):
                tg.create_task(self._embed_sub_batch(batch, all_embeddings, idx))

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
        embeddings = await self._request_embeddings(texts)
        results_container[index] = embeddings

    async def _request_embeddings(self, texts: list[str]) -> list[list[float]]:
        """POST /embeddings with input as list of strings; returns list of embeddings in order."""
        body: dict = {"model": self.model_id, "input": texts if len(texts) > 1 else texts[0]}
        if self.dimension is not None:
            body["dimensions"] = self.dimension

        for attempt in range(MAX_RETRIES):
            try:
                start = time.monotonic()
                response = await self.client.post("/embeddings", json=body)
                latency_ms = (time.monotonic() - start) * 1000

                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < MAX_RETRIES - 1:
                        wait = RETRY_BACKOFF_BASE**attempt
                        logger.warning(
                            "openrouter_embedding_throttled_or_error",
                            status=response.status_code,
                            attempt=attempt,
                            wait_seconds=wait,
                        )
                        await asyncio.sleep(wait)
                        continue
                    raise ExternalServiceError(
                        f"OpenRouter embedding error: HTTP {response.status_code} after {MAX_RETRIES} retries"
                    )

                response.raise_for_status()
                data = response.json()

                if "data" not in data:
                    raise ExternalServiceError(f"Unexpected OpenRouter embedding response: {list(data.keys())}")

                embeddings = []
                for item in data["data"]:
                    if "embedding" not in item:
                        raise ExternalServiceError("OpenRouter embedding item missing 'embedding' key")
                    embeddings.append(item["embedding"])

                logger.debug(
                    "embedding_generated",
                    model_id=self.model_id,
                    count=len(embeddings),
                    dimension=len(embeddings[0]) if embeddings else 0,
                    latency_ms=round(latency_ms, 2),
                )
                return embeddings

            except httpx.HTTPStatusError as e:
                raise ExternalServiceError(f"OpenRouter embedding error: {e}") from e
            except ExternalServiceError:
                raise

        raise ExternalServiceError("OpenRouter embedding: max retries exceeded")
