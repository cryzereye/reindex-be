from pydantic import BaseModel


class LLMRequest(BaseModel):
    prompt: str
    system_prompt: str | None = None
    max_tokens: int = 2048
    temperature: float = 0.1


class LLMResponse(BaseModel):
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0


class EmbeddingRequest(BaseModel):
    text: str


class EmbeddingResponse(BaseModel):
    embedding: list[float]
    dimension: int
