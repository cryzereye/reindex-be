import re

from app.shared.chunking.base import ChunkingStrategy, TextChunk

# Sentence boundary regex: matches ., !, ? followed by whitespace or end-of-string
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


class SentenceChunker(ChunkingStrategy):
    def __init__(self, chunk_size: int = 512, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[TextChunk]:
        if not text.strip():
            return []

        sentences = SENTENCE_BOUNDARY.split(text)
        chunks: list[TextChunk] = []
        current_sentences: list[str] = []
        current_length = 0
        char_offset = 0
        index = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            sentence_len = len(sentence)

            if current_length + sentence_len > self.chunk_size and current_sentences:
                # Emit current chunk
                chunk_text = " ".join(current_sentences)
                start_char = char_offset
                end_char = start_char + len(chunk_text)
                chunks.append(
                    TextChunk(
                        content=chunk_text,
                        index=index,
                        start_char=start_char,
                        end_char=end_char,
                    )
                )
                index += 1

                # Overlap: keep last sentences that fit within overlap window
                overlap_sentences: list[str] = []
                overlap_len = 0
                for s in reversed(current_sentences):
                    if overlap_len + len(s) > self.overlap:
                        break
                    overlap_sentences.insert(0, s)
                    overlap_len += len(s) + 1

                char_offset = end_char - overlap_len if overlap_len > 0 else end_char
                current_sentences = overlap_sentences
                current_length = overlap_len

            current_sentences.append(sentence)
            current_length += sentence_len + 1

        # Emit remaining
        if current_sentences:
            chunk_text = " ".join(current_sentences)
            chunks.append(
                TextChunk(
                    content=chunk_text,
                    index=index,
                    start_char=char_offset,
                    end_char=char_offset + len(chunk_text),
                )
            )

        return chunks
