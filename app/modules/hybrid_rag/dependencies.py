from fastapi import Depends
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.document_processing.repository import ChunkRepository
from app.modules.hybrid_rag.qdrant_repository import QdrantHybridRepository
from app.modules.hybrid_rag.service import HybridRAGService
from app.modules.hybrid_rag.sparse_encoder import SparseEncoder
from app.shared.bedrock.client import get_bedrock_client
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService


async def get_hybrid_rag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> HybridRAGService:
    bedrock_client = get_bedrock_client()
    qdrant_client = AsyncQdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)

    return HybridRAGService(
        qdrant_repo=QdrantHybridRepository(qdrant_client, settings.QDRANT_HYBRID_COLLECTION),
        embedding_service=BedrockEmbeddingService(
            bedrock_client, settings.BEDROCK_EMBEDDING_MODEL_ID, settings.BEDROCK_EMBEDDING_DIMENSION
        ),
        llm_service=BedrockLLMService(bedrock_client, settings.BEDROCK_LLM_MODEL_ID),
        sparse_encoder=SparseEncoder(),
        chunk_repo=ChunkRepository(db),
    )
