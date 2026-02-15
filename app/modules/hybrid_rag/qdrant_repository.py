import structlog
from qdrant_client import AsyncQdrantClient, models

from app.exceptions import ExternalServiceError

logger = structlog.get_logger()


class QdrantHybridRepository:
    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        self.client = client
        self.collection_name = collection_name

    async def ensure_collection(self, dense_vector_size: int) -> None:
        """Create hybrid collection with both dense and sparse vector configs."""
        collections = await self.client.get_collections()
        existing = [c.name for c in collections.collections]

        if self.collection_name not in existing:
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config={
                    "dense": models.VectorParams(
                        size=dense_vector_size,
                        distance=models.Distance.COSINE,
                    ),
                },
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        modifier=models.Modifier.IDF,
                    ),
                },
            )
            logger.info(
                "qdrant_hybrid_collection_created",
                collection=self.collection_name,
                dense_size=dense_vector_size,
            )

    async def upsert_hybrid(self, points: list[models.PointStruct]) -> None:
        """Upsert points with both dense and sparse vectors."""
        try:
            await self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )
            logger.info("qdrant_hybrid_vectors_upserted", collection=self.collection_name, count=len(points))
        except Exception as e:
            raise ExternalServiceError(f"Qdrant hybrid upsert failed: {e}") from e

    async def hybrid_search(
        self,
        dense_vector: list[float],
        sparse_vector: models.SparseVector,
        top_k: int = 5,
    ) -> list[models.ScoredPoint]:
        """Hybrid search using RRF (Reciprocal Rank Fusion) via Qdrant's prefetch + fusion."""
        try:
            results = await self.client.query_points(
                collection_name=self.collection_name,
                prefetch=[
                    models.Prefetch(
                        query=dense_vector,
                        using="dense",
                        limit=top_k * 2,
                    ),
                    models.Prefetch(
                        query=sparse_vector,
                        using="sparse",
                        limit=top_k * 2,
                    ),
                ],
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                limit=top_k,
                with_payload=True,
            )
            return results.points
        except Exception as e:
            raise ExternalServiceError(f"Qdrant hybrid search failed: {e}") from e

    async def delete_by_document_id(self, document_id: str) -> None:
        """Delete all vectors for a given document."""
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="document_id",
                                match=models.MatchValue(value=document_id),
                            )
                        ]
                    )
                ),
            )
        except Exception as e:
            raise ExternalServiceError(f"Qdrant hybrid delete failed: {e}") from e
