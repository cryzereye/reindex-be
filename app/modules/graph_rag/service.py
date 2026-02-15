import asyncio
import time
from uuid import UUID

import structlog

from app.modules.graph_rag.entity_extractor import LLMEntityExtractor
from app.modules.graph_rag.exceptions import EntityNotFoundError
from app.modules.graph_rag.neo4j_repository import Neo4jRepository
from app.modules.graph_rag.schemas import (
    EntityCreate,
    EntityResponse,
    GraphContext,
    GraphQueryRequest,
    RelationCreate,
    RelationResponse,
)
from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest
from app.shared.schemas.query import QueryMetadata, QueryResponse, QueryStrategy, SourceDocument

logger = structlog.get_logger()

RAG_SYSTEM_PROMPT = """You are a helpful assistant. Answer the user's question based on the provided knowledge graph context.
The context contains entities and their relationships extracted from documents.

Knowledge Graph Context:
{context}"""

ENTITY_EXTRACTION_PROMPT = """Given this question, identify the key entities mentioned that should be looked up in a knowledge graph.
Return ONLY a JSON array of entity names, e.g.: ["Entity1", "Entity2"]

Question: {query}"""


class GraphRAGService:
    def __init__(
        self,
        neo4j_repo: Neo4jRepository,
        llm_service: BedrockLLMService,
        entity_extractor: LLMEntityExtractor,
        chunk_repo: object,
    ) -> None:
        self.neo4j_repo = neo4j_repo
        self.llm_service = llm_service
        self.entity_extractor = entity_extractor
        self.chunk_repo = chunk_repo

    async def query(self, request: GraphQueryRequest) -> QueryResponse:
        start = time.monotonic()

        # Step 1: Extract key entities from query using LLM
        entity_response = await self.llm_service.generate(
            LLMRequest(
                prompt=ENTITY_EXTRACTION_PROMPT.format(query=request.query),
                temperature=0.0,
                max_tokens=256,
            )
        )

        # Parse entity names from LLM response
        import json

        try:
            text = entity_response.text.strip()
            if text.startswith("```"):
                text = "\n".join(text.split("\n")[1:-1])
            entity_names = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            entity_names = []

        # Step 2: Look up entities in Neo4j
        found_entities: list[EntityResponse] = []
        if entity_names:
            async with asyncio.TaskGroup() as tg:
                search_tasks = [
                    tg.create_task(self.neo4j_repo.search_entities(name=name, limit=request.top_k_entities))
                    for name in entity_names[:10]  # Limit to prevent excessive queries
                ]

            for task in search_tasks:
                found_entities.extend(task.result())

        # Step 3: Traverse graph from found entities
        entity_ids = list({e.id for e in found_entities})
        graph_context = GraphContext(entities=[], relations=[], subgraph_text="No relevant entities found.")

        if entity_ids:
            graph_context = await self.neo4j_repo.traverse(
                entity_ids=entity_ids[:request.top_k_entities],
                max_hops=request.max_hops,
            )

        # Step 4: Generate answer using graph context
        llm_response = await self.llm_service.generate(
            LLMRequest(
                prompt=request.query,
                system_prompt=RAG_SYSTEM_PROMPT.format(context=graph_context.subgraph_text),
            )
        )

        latency_ms = (time.monotonic() - start) * 1000

        sources = [
            SourceDocument(
                content=f"[{e.type}] {e.name}",
                score=1.0,
                document_id=e.properties.get("document_id"),
            )
            for e in graph_context.entities[:10]
        ]

        return QueryResponse(
            answer=llm_response.text,
            sources=sources,
            metadata=QueryMetadata(
                latency_ms=latency_ms,
                tokens_used=llm_response.input_tokens + llm_response.output_tokens,
                cache_hit=False,
                strategy=QueryStrategy.GRAPH,
            ),
        )

    async def ingest_document(self, document_id: UUID) -> dict[str, object]:
        """Extract entities and relations from a document's chunks and store in Neo4j.

        Uses TaskGroup to process multiple chunks in parallel.
        """
        from app.modules.document_processing.repository import ChunkRepository

        chunk_repo: ChunkRepository = self.chunk_repo
        chunks = await chunk_repo.get_by_document_id(document_id)

        if not chunks:
            return {"entities_created": 0, "relations_created": 0}

        # Extract entities from all chunks in parallel via TaskGroup
        extraction_results: list[dict] = []

        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(self.entity_extractor.extract(chunk.content))
                for chunk in chunks
            ]

        extraction_results = [task.result() for task in tasks]

        # Aggregate and deduplicate entities
        entity_map: dict[str, EntityCreate] = {}
        all_relations: list[dict] = []

        for idx, result in enumerate(extraction_results):
            chunk = chunks[idx]
            for entity_data in result.get("entities", []):
                key = f"{entity_data['name'].lower()}:{entity_data['type'].lower()}"
                if key not in entity_map:
                    entity_map[key] = EntityCreate(
                        name=entity_data["name"],
                        type=entity_data["type"],
                        properties={
                            "document_id": str(document_id),
                            "chunk_id": str(chunk.id),
                        },
                    )

            for rel_data in result.get("relations", []):
                all_relations.append(rel_data)

        # Create entities in Neo4j
        created_entities: dict[str, EntityResponse] = {}
        for entity_create in entity_map.values():
            entity = await self.neo4j_repo.create_entity(entity_create)
            created_entities[entity.name.lower()] = entity

        # Create relations
        relations_created = 0
        for rel_data in all_relations:
            source_name = rel_data.get("source", "").lower()
            target_name = rel_data.get("target", "").lower()

            source = created_entities.get(source_name)
            target = created_entities.get(target_name)

            if source and target:
                await self.neo4j_repo.create_relation(
                    RelationCreate(
                        source_entity_id=source.id,
                        target_entity_id=target.id,
                        relation_type=rel_data.get("relation_type", "RELATED_TO"),
                    )
                )
                relations_created += 1

        logger.info(
            "document_graph_ingested",
            document_id=str(document_id),
            entities=len(created_entities),
            relations=relations_created,
        )

        return {"entities_created": len(created_entities), "relations_created": relations_created}

    # CRUD operations
    async def create_entity(self, entity: EntityCreate) -> EntityResponse:
        return await self.neo4j_repo.create_entity(entity)

    async def get_entity(self, entity_id: str) -> EntityResponse:
        entity = await self.neo4j_repo.get_entity(entity_id)
        if not entity:
            raise EntityNotFoundError(entity_id)
        return entity

    async def search_entities(
        self, name: str | None = None, entity_type: str | None = None
    ) -> list[EntityResponse]:
        return await self.neo4j_repo.search_entities(name=name, entity_type=entity_type)

    async def create_relation(self, relation: RelationCreate) -> RelationResponse:
        return await self.neo4j_repo.create_relation(relation)

    async def get_relations(self) -> list[RelationResponse]:
        return await self.neo4j_repo.get_relations()

    async def delete_entity(self, entity_id: str) -> None:
        await self.neo4j_repo.delete_entity(entity_id)

    async def delete_relation(self, relation_id: str) -> None:
        await self.neo4j_repo.delete_relation(relation_id)
