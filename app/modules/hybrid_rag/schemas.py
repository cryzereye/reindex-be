from uuid import UUID

from pydantic import BaseModel, Field


class HybridQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    top_k: int = Field(5, ge=1, le=50)
    dense_weight: float = Field(0.7, ge=0.0, le=1.0)
    sparse_weight: float = Field(0.3, ge=0.0, le=1.0)


class HybridIndexRequest(BaseModel):
    document_ids: list[UUID]
