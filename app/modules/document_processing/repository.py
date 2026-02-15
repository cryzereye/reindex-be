from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.document_processing.models import Document, DocumentChunk, DocumentStatus
from app.shared.database.base_repository import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Document)

    async def update_status(self, document_id: UUID, status: DocumentStatus, error_message: str | None = None) -> None:
        doc = await self.get_by_id(document_id)
        if doc:
            doc.status = status
            doc.error_message = error_message
            await self.session.flush()

    async def set_parsed_data(
        self, document_id: UUID, raw_text: str, page_count: int
    ) -> None:
        doc = await self.get_by_id(document_id)
        if doc:
            doc.raw_text = raw_text
            doc.page_count = page_count
            doc.status = DocumentStatus.PROCESSING
            await self.session.flush()

    async def get_with_chunk_count(self, document_id: UUID) -> tuple[Document | None, int]:
        doc = await self.get_by_id(document_id)
        if not doc:
            return None, 0
        stmt = select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
        result = await self.session.execute(stmt)
        count = result.scalar_one()
        return doc, count


class ChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, DocumentChunk)

    async def get_by_document_id(self, document_id: UUID, offset: int = 0, limit: int = 100) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_create(self, chunks: list[DocumentChunk]) -> None:
        self.session.add_all(chunks)
        await self.session.flush()

    async def count_by_document_id(self, document_id: UUID) -> int:
        stmt = select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
        result = await self.session.execute(stmt)
        return result.scalar_one()
