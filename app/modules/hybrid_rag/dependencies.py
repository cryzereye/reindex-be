from fastapi import Depends
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.document_processing.repository import ChunkRepository
from app.modules.hybrid_rag.qdrant_repository import QdrantHybridRepository
from app.modules.hybrid_rag.service import HybridRAGService
from app.modules.hybrid_rag.sparse_encoder import SparseEncoder
from app.shared.model_providers import get_embedding_service, get_llm_service


async def get_hybrid_rag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> HybridRAGService:
    qdrant_client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)

    return HybridRAGService(
        qdrant_repo=QdrantHybridRepository(qdrant_client, settings.QDRANT_HYBRID_COLLECTION),
        embedding_service=get_embedding_service(settings),
        llm_service=get_llm_service(settings),
        sparse_encoder=SparseEncoder(),
        chunk_repo=ChunkRepository(db),
    )
