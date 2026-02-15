import structlog
from qdrant_client import AsyncQdrantClient, models

from app.exceptions import ExternalServiceError

logger = structlog.get_logger()


class QdrantDenseRepository:
    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        self.client = client
        self.collection_name = collection_name

    async def ensure_collection(self, vector_size: int) -> None:
        """Create collection if it doesn't exist."""
        collections = await self.client.get_collections()
        existing = [c.name for c in collections.collections]

        if self.collection_name not in existing:
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
            logger.info("qdrant_collection_created", collection=self.collection_name, vector_size=vector_size)

    async def upsert_vectors(self, points: list[models.PointStruct]) -> None:
        """Upsert vectors into the collection."""
        try:
            await self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )
            logger.info("qdrant_vectors_upserted", collection=self.collection_name, count=len(points))
        except Exception as e:
            raise ExternalServiceError(f"Qdrant upsert failed: {e}") from e

    async def search(
        self,
        query_vector: list[float],
        top_k: int = 5,
        score_threshold: float | None = None,
    ) -> list[models.ScoredPoint]:
        """Search for similar vectors."""
        try:
            results = await self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
                with_payload=True,
            )
            return results.points
        except Exception as e:
            raise ExternalServiceError(f"Qdrant search failed: {e}") from e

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
            logger.info("qdrant_vectors_deleted", collection=self.collection_name, document_id=document_id)
        except Exception as e:
            raise ExternalServiceError(f"Qdrant delete failed: {e}") from e
