import asyncio
import time
from uuid import UUID

import structlog
from qdrant_client import models

from app.modules.hybrid_rag.qdrant_repository import QdrantHybridRepository
from app.modules.hybrid_rag.schemas import HybridIndexRequest, HybridQueryRequest
from app.modules.hybrid_rag.sparse_encoder import SparseEncoder
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest
from app.shared.schemas.query import QueryMetadata, QueryResponse, QueryStrategy, SourceDocument

logger = structlog.get_logger()

RAG_SYSTEM_PROMPT = """You are a helpful assistant. Answer the user's question based on the provided context.
If the context doesn't contain enough information to fully answer, say so and provide what you can.

Context:
{context}"""


class HybridRAGService:
    def __init__(
        self,
        qdrant_repo: QdrantHybridRepository,
        embedding_service: BedrockEmbeddingService,
        llm_service: BedrockLLMService,
        sparse_encoder: SparseEncoder,
        chunk_repo: object,
    ) -> None:
        self.qdrant_repo = qdrant_repo
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        self.sparse_encoder = sparse_encoder
        self.chunk_repo = chunk_repo

    async def query(self, request: HybridQueryRequest) -> QueryResponse:
        start = time.monotonic()

        # Step 1: Generate dense + sparse embeddings in parallel via TaskGroup
        dense_embedding: list[float] = []
        sparse_embedding: models.SparseVector | None = None

        async with asyncio.TaskGroup() as tg:
            async def embed_dense() -> None:
                nonlocal dense_embedding
                dense_embedding = await self.embedding_service.embed_text(request.query)

            async def embed_sparse() -> None:
                nonlocal sparse_embedding
                sparse_embedding = await self.sparse_encoder.encode(request.query)

            tg.create_task(embed_dense())
            tg.create_task(embed_sparse())

        assert sparse_embedding is not None

        # Step 2: Hybrid search with RRF fusion
        results = await self.qdrant_repo.hybrid_search(
            dense_vector=dense_embedding,
            sparse_vector=sparse_embedding,
            top_k=request.top_k,
        )

        # Step 3: Build context
        sources: list[SourceDocument] = []
        context_parts: list[str] = []

        for point in results:
            content = point.payload.get("content", "") if point.payload else ""
            doc_id = point.payload.get("document_id") if point.payload else None
            chunk_id = point.payload.get("chunk_id") if point.payload else None

            sources.append(
                SourceDocument(
                    content=content[:500],
                    score=point.score,
                    document_id=doc_id,
                    chunk_id=chunk_id,
                )
            )
            context_parts.append(content)

        context = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found."

        # Step 4: Generate answer
        llm_response = await self.llm_service.generate(
            LLMRequest(
                prompt=request.query,
                system_prompt=RAG_SYSTEM_PROMPT.format(context=context),
            )
        )

        latency_ms = (time.monotonic() - start) * 1000

        return QueryResponse(
            answer=llm_response.text,
            sources=sources,
            metadata=QueryMetadata(
                latency_ms=latency_ms,
                tokens_used=llm_response.input_tokens + llm_response.output_tokens,
                cache_hit=False,
                strategy=QueryStrategy.HYBRID,
            ),
        )

    async def index_documents(self, request: HybridIndexRequest) -> dict[str, object]:
        """Index document chunks with both dense and sparse vectors in parallel."""
        from app.modules.document_processing.repository import ChunkRepository

        chunk_repo: ChunkRepository = self.chunk_repo
        total_indexed = 0

        for doc_id in request.document_ids:
            chunks = await chunk_repo.get_by_document_id(doc_id)
            if not chunks:
                logger.warning("no_chunks_for_document", document_id=str(doc_id))
                continue

            texts = [c.content for c in chunks]

            # Generate dense + sparse embeddings in parallel via TaskGroup
            dense_embeddings: list[list[float]] = []
            sparse_embeddings: list[models.SparseVector] = []

            async with asyncio.TaskGroup() as tg:
                async def embed_dense_batch() -> None:
                    nonlocal dense_embeddings
                    dense_embeddings = await self.embedding_service.embed_batch(texts)

                async def embed_sparse_batch() -> None:
                    nonlocal sparse_embeddings
                    sparse_embeddings = await self.sparse_encoder.encode_batch(texts)

                tg.create_task(embed_dense_batch())
                tg.create_task(embed_sparse_batch())

            # Build Qdrant points with named vectors
            points = [
                models.PointStruct(
                    id=str(chunk.id),
                    vector={
                        "dense": dense_emb,
                        "sparse": sparse_emb,
                    },
                    payload={
                        "content": chunk.content,
                        "document_id": str(doc_id),
                        "chunk_id": str(chunk.id),
                        "chunk_index": chunk.chunk_index,
                    },
                )
                for chunk, dense_emb, sparse_emb in zip(chunks, dense_embeddings, sparse_embeddings, strict=True)
            ]

            await self.qdrant_repo.upsert_hybrid(points)
            total_indexed += len(points)

            logger.info("document_indexed_hybrid", document_id=str(doc_id), chunks=len(points))

        return {"total_indexed": total_indexed, "document_count": len(request.document_ids)}
