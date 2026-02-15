from datetime import datetime, timezone

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.cag.models import QueryCache


class CacheRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find_similar_query(
        self, embedding: list[float], threshold: float, limit: int = 1
    ) -> list[tuple[QueryCache, float]]:
        """Find cached entries with similar query embeddings using cosine distance."""
        embedding_str = f"[{','.join(str(x) for x in embedding)}]"
        stmt = (
            select(
                QueryCache,
                (1 - QueryCache.query_embedding.cosine_distance(text(f"'{embedding_str}'::vector"))).label(
                    "similarity"
                ),
            )
            .where(
                (1 - QueryCache.query_embedding.cosine_distance(text(f"'{embedding_str}'::vector"))) >= threshold
            )
            .order_by(QueryCache.query_embedding.cosine_distance(text(f"'{embedding_str}'::vector")))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]

    async def find_similar_answer(
        self, embedding: list[float], threshold: float, limit: int = 1
    ) -> list[tuple[QueryCache, float]]:
        """Find cached entries with similar answer embeddings."""
        embedding_str = f"[{','.join(str(x) for x in embedding)}]"
        stmt = (
            select(
                QueryCache,
                (1 - QueryCache.answer_embedding.cosine_distance(text(f"'{embedding_str}'::vector"))).label(
                    "similarity"
                ),
            )
            .where(
                (1 - QueryCache.answer_embedding.cosine_distance(text(f"'{embedding_str}'::vector"))) >= threshold
            )
            .order_by(QueryCache.answer_embedding.cosine_distance(text(f"'{embedding_str}'::vector")))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]

    async def create_entry(
        self,
        query_text: str,
        query_embedding: list[float],
        answer_text: str,
        answer_embedding: list[float],
        model_id: str,
    ) -> QueryCache:
        entry = QueryCache(
            query_text=query_text,
            query_embedding=query_embedding,
            answer_text=answer_text,
            answer_embedding=answer_embedding,
            model_id=model_id,
        )
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def increment_hit(self, entry: QueryCache) -> None:
        entry.hit_count += 1
        entry.last_accessed_at = datetime.now(timezone.utc)
        await self.session.flush()

    async def get_stats(self) -> dict[str, object]:
        total_stmt = select(func.count()).select_from(QueryCache)
        total_result = await self.session.execute(total_stmt)
        total = total_result.scalar_one()

        hits_stmt = select(func.sum(QueryCache.hit_count)).select_from(QueryCache)
        hits_result = await self.session.execute(hits_stmt)
        total_hits = hits_result.scalar_one() or 0

        avg_stmt = select(func.avg(QueryCache.hit_count)).select_from(QueryCache)
        avg_result = await self.session.execute(avg_stmt)
        avg_hits = avg_result.scalar_one() or 0.0

        return {"total_entries": total, "total_hits": total_hits, "avg_hit_count": float(avg_hits)}

    async def clear_cache(self, before_date: datetime | None = None) -> int:
        if before_date:
            stmt = delete(QueryCache).where(QueryCache.created_at < before_date)
        else:
            stmt = delete(QueryCache)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount
