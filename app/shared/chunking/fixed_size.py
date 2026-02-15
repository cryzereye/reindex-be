from app.shared.chunking.base import ChunkingStrategy, TextChunk


class FixedSizeChunker(ChunkingStrategy):
    def __init__(self, chunk_size: int = 512, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[TextChunk]:
        if not text.strip():
            return []

        chunks: list[TextChunk] = []
        start = 0
        index = 0

        while start < len(text):
            end = start + self.chunk_size

            # Avoid cutting mid-word: look for last space before the boundary
            if end < len(text):
                last_space = text.rfind(" ", start, end)
                if last_space > start:
                    end = last_space

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    TextChunk(
                        content=chunk_text,
                        index=index,
                        start_char=start,
                        end_char=end,
                    )
                )
                index += 1

            start = end - self.overlap if end - self.overlap > start else end

        return chunks
