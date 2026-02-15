from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.cag.repository import CacheRepository
from app.modules.cag.service import CAGService
from app.shared.model_providers import get_embedding_service, get_llm_service


def _model_id(settings: Settings) -> str:
    return settings.BEDROCK_LLM_MODEL_ID if settings.LLM_PROVIDER == "bedrock" else settings.OPENROUTER_LLM_MODEL


async def get_cag_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> CAGService:
    return CAGService(
        repository=CacheRepository(db),
        embedding_service=get_embedding_service(settings),
        llm_service=get_llm_service(settings),
        model_id=_model_id(settings),
    )
