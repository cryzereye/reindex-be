from datetime import datetime
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base_model import Base


class QueryCache(Base):
    __tablename__ = "query_cache"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    query_text: Mapped[str] = mapped_column(Text)
    query_embedding: Mapped[list[float]] = mapped_column(Vector(1024))
    answer_text: Mapped[str] = mapped_column(Text)
    answer_embedding: Mapped[list[float]] = mapped_column(Vector(1024))
    hit_count: Mapped[int] = mapped_column(Integer, default=0)
    model_id: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index(
            "ix_query_cache_query_embedding",
            query_embedding,
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"query_embedding": "vector_cosine_ops"},
        ),
        Index(
            "ix_query_cache_answer_embedding",
            answer_embedding,
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"answer_embedding": "vector_cosine_ops"},
        ),
    )
