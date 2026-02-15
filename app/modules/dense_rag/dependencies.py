from fastapi import Depends
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.dense_rag.qdrant_repository import QdrantDenseRepository
from app.modules.dense_rag.service import DenseRAGService
from app.modules.document_processing.repository import ChunkRepository
from app.shared.model_providers import get_embedding_service, get_llm_service


async def get_dense_rag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> DenseRAGService:
    qdrant_client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)

    return DenseRAGService(
        qdrant_repo=QdrantDenseRepository(qdrant_client, settings.QDRANT_DENSE_COLLECTION),
        embedding_service=get_embedding_service(settings),
        llm_service=get_llm_service(settings),
        chunk_repo=ChunkRepository(db),
    )
