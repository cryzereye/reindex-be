from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.cag.repository import CacheRepository
from app.modules.cag.service import CAGService
from app.shared.bedrock.client import get_bedrock_client
from app.shared.bedrock.embedding_service import BedrockEmbeddingService
from app.shared.bedrock.llm_service import BedrockLLMService


async def get_cag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> CAGService:
    bedrock_client = get_bedrock_client()
    return CAGService(
        repository=CacheRepository(db),
        embedding_service=BedrockEmbeddingService(
            bedrock_client, settings.BEDROCK_EMBEDDING_MODEL_ID, settings.BEDROCK_EMBEDDING_DIMENSION
        ),
        llm_service=BedrockLLMService(bedrock_client, settings.BEDROCK_LLM_MODEL_ID),
        model_id=settings.BEDROCK_LLM_MODEL_ID,
    )
