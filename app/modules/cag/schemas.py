from pydantic import BaseModel, Field


class CAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    similarity_threshold: float = Field(0.92, ge=0.0, le=1.0)
    top_k: int = Field(5, ge=1, le=50)


class CachedAnswer(BaseModel):
    answer: str
    similarity_score: float
    cache_hit: bool
    cached_query: str | None = None


class CacheStats(BaseModel):
    total_entries: int
    total_hits: int
    avg_hit_count: float
