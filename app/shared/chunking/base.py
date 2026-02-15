from abc import ABC, abstractmethod

from pydantic import BaseModel


class TextChunk(BaseModel):
    content: str
    index: int
    start_char: int
    end_char: int
    metadata: dict[str, object] = {}


class ChunkingStrategy(ABC):
    @abstractmethod
    def chunk(self, text: str) -> list[TextChunk]:
        ...
