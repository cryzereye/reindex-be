import neo4j
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.document_processing.repository import ChunkRepository
from app.modules.graph_rag.entity_extractor import LLMEntityExtractor
from app.modules.graph_rag.neo4j_repository import Neo4jRepository
from app.modules.graph_rag.service import GraphRAGService
from app.shared.model_providers import get_llm_service


async def get_graph_rag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> GraphRAGService:
    llm_service = get_llm_service(settings)

    driver = neo4j.AsyncGraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )

    return GraphRAGService(
        neo4j_repo=Neo4jRepository(driver),
        llm_service=llm_service,
        entity_extractor=LLMEntityExtractor(llm_service),
        chunk_repo=ChunkRepository(db),
    )
