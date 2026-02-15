from uuid import UUID

from pydantic import BaseModel, Field


class DenseQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    top_k: int = Field(5, ge=1, le=50)
    score_threshold: float | None = None


class DenseIndexRequest(BaseModel):
    document_ids: list[UUID]
