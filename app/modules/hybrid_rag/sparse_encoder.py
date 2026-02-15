import asyncio
from concurrent.futures import ThreadPoolExecutor

import structlog
from qdrant_client.models import SparseVector

logger = structlog.get_logger()

_encoder_instance = None
_executor = ThreadPoolExecutor(max_workers=4)


def _get_encoder():
    """Lazy-load the SPLADE sparse embedding model."""
    global _encoder_instance
    if _encoder_instance is None:
        from fastembed import SparseTextEmbedding

        _encoder_instance = SparseTextEmbedding("prithivida/Splade_PP_en_v1")
        logger.info("splade_model_loaded")
    return _encoder_instance


def _encode_sync(text: str) -> SparseVector:
    """Encode a single text to sparse vector (CPU-bound, runs in thread)."""
    encoder = _get_encoder()
    result = list(encoder.embed([text]))[0]
    return SparseVector(
        indices=result.indices.tolist(),
        values=result.values.tolist(),
    )


def _encode_batch_sync(texts: list[str]) -> list[SparseVector]:
    """Encode a batch of texts to sparse vectors."""
    encoder = _get_encoder()
    results = list(encoder.embed(texts))
    return [
        SparseVector(
            indices=r.indices.tolist(),
            values=r.values.tolist(),
        )
        for r in results
    ]


class SparseEncoder:
    """SPLADE sparse vector encoder using fastembed.

    Uses ThreadPoolExecutor for CPU-bound encoding — benefits from
    Python 3.14's free-threading for true parallel execution.
    """

    async def encode(self, text: str) -> SparseVector:
        """Encode a single text to a sparse vector."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, _encode_sync, text)

    async def encode_batch(self, texts: list[str]) -> list[SparseVector]:
        """Encode a batch of texts to sparse vectors using thread pool."""
        if not texts:
            return []
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, _encode_batch_sync, texts)
