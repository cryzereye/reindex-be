from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.document_processing.repository import ChunkRepository, DocumentRepository
from app.modules.document_processing.service import DocumentService


async def get_document_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> DocumentService:
    return DocumentService(
        document_repo=DocumentRepository(db),
        chunk_repo=ChunkRepository(db),
        settings=settings,
    )
