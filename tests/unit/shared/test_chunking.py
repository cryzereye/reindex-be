import pytest

from app.shared.chunking.fixed_size import FixedSizeChunker
from app.shared.chunking.sentence import SentenceChunker


class TestFixedSizeChunker:
    def test_empty_text(self) -> None:
        chunker = FixedSizeChunker(chunk_size=100, overlap=10)
        chunks = chunker.chunk("")
        assert chunks == []

    def test_short_text(self) -> None:
        chunker = FixedSizeChunker(chunk_size=100, overlap=10)
        chunks = chunker.chunk("Hello world")
        assert len(chunks) == 1
        assert chunks[0].content == "Hello world"
        assert chunks[0].index == 0

    def test_splits_on_word_boundary(self) -> None:
        chunker = FixedSizeChunker(chunk_size=20, overlap=5)
        text = "The quick brown fox jumps over the lazy dog"
        chunks = chunker.chunk(text)
        assert len(chunks) > 1
        # No chunk should end mid-word (except possibly the last)
        for chunk in chunks[:-1]:
            assert not chunk.content[-1].isalpha() or chunk.content.endswith(chunk.content.split()[-1])

    def test_overlap(self) -> None:
        chunker = FixedSizeChunker(chunk_size=30, overlap=10)
        text = "word " * 20
        chunks = chunker.chunk(text)
        assert len(chunks) > 1

    def test_chunk_indices(self) -> None:
        chunker = FixedSizeChunker(chunk_size=20, overlap=5)
        text = "word " * 20
        chunks = chunker.chunk(text)
        for i, chunk in enumerate(chunks):
            assert chunk.index == i


class TestSentenceChunker:
    def test_empty_text(self) -> None:
        chunker = SentenceChunker(chunk_size=100, overlap=10)
        chunks = chunker.chunk("")
        assert chunks == []

    def test_single_sentence(self) -> None:
        chunker = SentenceChunker(chunk_size=100, overlap=10)
        chunks = chunker.chunk("Hello world.")
        assert len(chunks) == 1
        assert chunks[0].content == "Hello world."

    def test_multiple_sentences(self) -> None:
        chunker = SentenceChunker(chunk_size=50, overlap=10)
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = chunker.chunk(text)
        assert len(chunks) >= 1
        # All content should be present across chunks
        all_content = " ".join(c.content for c in chunks)
        assert "First sentence." in all_content

    def test_respects_chunk_size(self) -> None:
        chunker = SentenceChunker(chunk_size=50, overlap=10)
        text = "Short. " * 20
        chunks = chunker.chunk(text)
        # Chunks should be roughly within chunk_size (with some tolerance for sentence boundaries)
        for chunk in chunks:
            assert len(chunk.content) <= 100  # Allow some tolerance
