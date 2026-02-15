import asyncio
import time
from uuid import UUID

import structlog
from qdrant_client import models

from app.modules.dense_rag.qdrant_repository import QdrantDenseRepository
from app.modules.dense_rag.schemas import DenseIndexRequest, DenseQueryRequest
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest
from app.shared.schemas.query import QueryMetadata, QueryResponse, QueryStrategy, SourceDocument

logger = structlog.get_logger()

RAG_SYSTEM_PROMPT = """You are a helpful assistant. Answer the user's question based on the provided context.
If the context doesn't contain enough information to fully answer, say so and provide what you can.

Context:
{context}"""


class DenseRAGService:
    def __init__(
        self,
        qdrant_repo: QdrantDenseRepository,
        embedding_service: BedrockEmbeddingService,
        llm_service: BedrockLLMService,
        chunk_repo: object,
    ) -> None:
        self.qdrant_repo = qdrant_repo
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        self.chunk_repo = chunk_repo

    async def query(self, request: DenseQueryRequest) -> QueryResponse:
        start = time.monotonic()

        # Step 1: Embed query
        query_embedding = await self.embedding_service.embed_text(request.query)

        # Step 2: Search Qdrant
        results = await self.qdrant_repo.search(
            query_vector=query_embedding,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
        )

        # Step 3: Build context from results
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

        # Step 4: Generate answer via LLM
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
                strategy=QueryStrategy.DENSE,
            ),
        )

    async def index_documents(self, request: DenseIndexRequest) -> dict[str, object]:
        """Index document chunks into Qdrant with parallel embedding via TaskGroup."""
        from app.modules.document_processing.repository import ChunkRepository

        chunk_repo: ChunkRepository = self.chunk_repo
        total_indexed = 0

        for doc_id in request.document_ids:
            chunks = await chunk_repo.get_by_document_id(doc_id)
            if not chunks:
                logger.warning("no_chunks_for_document", document_id=str(doc_id))
                continue

            # Parallel embedding of all chunks via TaskGroup
            texts = [c.content for c in chunks]
            embeddings = await self.embedding_service.embed_batch(texts)

            # Build Qdrant points
            points = [
                models.PointStruct(
                    id=str(chunk.id),
                    vector=embedding,
                    payload={
                        "content": chunk.content,
                        "document_id": str(doc_id),
                        "chunk_id": str(chunk.id),
                        "chunk_index": chunk.chunk_index,
                    },
                )
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ]

            await self.qdrant_repo.upsert_vectors(points)
            total_indexed += len(points)

            logger.info("document_indexed_dense", document_id=str(doc_id), chunks=len(points))

        return {"total_indexed": total_indexed, "document_count": len(request.document_ids)}
