import asyncio
import time

import structlog

from app.modules.cag.repository import CacheRepository
from app.modules.cag.schemas import CAGQueryRequest, CacheStats
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest
from app.shared.schemas.query import QueryMetadata, QueryResponse, QueryStrategy, SourceDocument

logger = structlog.get_logger()


class CAGService:
    def __init__(
        self,
        repository: CacheRepository,
        embedding_service: BedrockEmbeddingService,
        llm_service: BedrockLLMService,
        model_id: str,
    ) -> None:
        self.repository = repository
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        self.model_id = model_id

    async def query(self, request: CAGQueryRequest) -> QueryResponse:
        start = time.monotonic()

        # Step 1: Embed the query
        query_embedding = await self.embedding_service.embed_text(request.query)

        # Step 2: Search both query and answer embeddings in parallel via TaskGroup
        query_matches: list = []
        answer_matches: list = []

        async with asyncio.TaskGroup() as tg:
            async def search_queries() -> None:
                nonlocal query_matches
                query_matches = await self.repository.find_similar_query(
                    query_embedding, request.similarity_threshold
                )

            async def search_answers() -> None:
                nonlocal answer_matches
                answer_matches = await self.repository.find_similar_answer(
                    query_embedding, request.similarity_threshold * 0.95  # Slightly lower threshold for answers
                )

            tg.create_task(search_queries())
            tg.create_task(search_answers())

        # Step 3: Check for cache hit (prefer query match over answer match)
        if query_matches:
            best_match, similarity = query_matches[0]
            await self.repository.increment_hit(best_match)
            latency_ms = (time.monotonic() - start) * 1000

            logger.info("cag_cache_hit", query=request.query[:100], similarity=similarity, source="query")

            return QueryResponse(
                answer=best_match.answer_text,
                sources=[
                    SourceDocument(
                        content=best_match.query_text,
                        score=similarity,
                    )
                ],
                metadata=QueryMetadata(
                    latency_ms=latency_ms,
                    cache_hit=True,
                    strategy=QueryStrategy.CAG,
                ),
            )

        if answer_matches:
            best_match, similarity = answer_matches[0]
            await self.repository.increment_hit(best_match)
            latency_ms = (time.monotonic() - start) * 1000

            logger.info("cag_cache_hit", query=request.query[:100], similarity=similarity, source="answer")

            return QueryResponse(
                answer=best_match.answer_text,
                sources=[
                    SourceDocument(
                        content=best_match.answer_text[:200],
                        score=similarity,
                    )
                ],
                metadata=QueryMetadata(
                    latency_ms=latency_ms,
                    cache_hit=True,
                    strategy=QueryStrategy.CAG,
                ),
            )

        # Step 4: Cache miss — generate answer via LLM
        logger.info("cag_cache_miss", query=request.query[:100])

        llm_response = await self.llm_service.generate(
            LLMRequest(
                prompt=request.query,
                system_prompt="You are a helpful assistant. Answer the user's question concisely and accurately.",
            )
        )

        # Step 5: Embed the answer and store in cache
        answer_embedding = await self.embedding_service.embed_text(llm_response.text)

        await self.repository.create_entry(
            query_text=request.query,
            query_embedding=query_embedding,
            answer_text=llm_response.text,
            answer_embedding=answer_embedding,
            model_id=self.model_id,
        )

        latency_ms = (time.monotonic() - start) * 1000

        return QueryResponse(
            answer=llm_response.text,
            sources=[],
            metadata=QueryMetadata(
                latency_ms=latency_ms,
                tokens_used=llm_response.input_tokens + llm_response.output_tokens,
                cache_hit=False,
                strategy=QueryStrategy.CAG,
            ),
        )

    async def get_stats(self) -> CacheStats:
        stats = await self.repository.get_stats()
        return CacheStats(**stats)

    async def clear_cache(self) -> int:
        return await self.repository.clear_cache()
