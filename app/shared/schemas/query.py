from enum import StrEnum

from pydantic import BaseModel, Field


class QueryStrategy(StrEnum):
    CAG = "cag"
    DENSE = "dense"
    HYBRID = "hybrid"
    GRAPH = "graph"


class SourceDocument(BaseModel):
    content: str
    score: float
    document_id: str | None = None
    chunk_id: str | None = None


class QueryMetadata(BaseModel):
    latency_ms: float
    tokens_used: int | None = None
    cache_hit: bool = False
    strategy: QueryStrategy


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    strategy: QueryStrategy
    top_k: int = Field(5, ge=1, le=50)
    filters: dict[str, object] | None = None


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceDocument] = []
    metadata: QueryMetadata
