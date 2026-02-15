import asyncio
from uuid import UUID

import structlog

from app.celery_app import celery
from app.config import get_settings
from app.modules.document_processing.models import DocumentChunk, DocumentStatus, FileType
from app.modules.document_processing.parsers.docx_parser import DocxParser
from app.modules.document_processing.parsers.pdf_parser import PDFParser
from app.modules.document_processing.parsers.txt_parser import TxtParser
from app.shared.chunking.fixed_size import FixedSizeChunker
from app.shared.chunking.sentence import SentenceChunker

logger = structlog.get_logger()

PARSERS = {
    FileType.PDF: PDFParser(),
    FileType.DOCX: DocxParser(),
    FileType.TXT: TxtParser(),
}


def _get_chunker(settings: object) -> object:
    if settings.CHUNKING_STRATEGY == "fixed":
        return FixedSizeChunker(chunk_size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP)
    return SentenceChunker(chunk_size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP)


@celery.task(bind=True, max_retries=3, default_retry_delay=30)
def parse_and_chunk_document(self, document_id: str) -> dict:
    """Parse a document and create chunks. Runs in Celery worker."""
    return asyncio.run(_parse_and_chunk(self, document_id))


async def _parse_and_chunk(task: object, document_id: str) -> dict:
    from app.shared.database.session import async_session_factory
    from app.modules.document_processing.repository import ChunkRepository, DocumentRepository

    settings = get_settings()

    async with async_session_factory() as session:
        doc_repo = DocumentRepository(session)
        chunk_repo = ChunkRepository(session)

        doc_uuid = UUID(document_id)
        doc = await doc_repo.get_by_id(doc_uuid)

        if not doc:
            logger.error("document_not_found_for_task", document_id=document_id)
            return {"status": "error", "detail": "Document not found"}

        try:
            # Update status to processing
            await doc_repo.update_status(doc_uuid, DocumentStatus.PROCESSING)
            await session.commit()

            # Parse document (PDF parsing uses ThreadPoolExecutor internally for large PDFs)
            parser = PARSERS.get(doc.file_type)
            if not parser:
                raise ValueError(f"No parser for file type: {doc.file_type}")

            parsed = parser.parse(doc.file_path)

            # Update raw text and page count
            await doc_repo.set_parsed_data(doc_uuid, parsed.text, parsed.page_count)
            await session.commit()

            # Chunk the text
            chunker = _get_chunker(settings)
            text_chunks = chunker.chunk(parsed.text)

            # Create chunk records
            chunk_records = [
                DocumentChunk(
                    document_id=doc_uuid,
                    content=tc.content,
                    chunk_index=tc.index,
                    start_char=tc.start_char,
                    end_char=tc.end_char,
                    metadata_=tc.metadata,
                )
                for tc in text_chunks
            ]
            await chunk_repo.bulk_create(chunk_records)

            # Mark as completed
            await doc_repo.update_status(doc_uuid, DocumentStatus.COMPLETED)
            await session.commit()

            logger.info(
                "document_processed",
                document_id=document_id,
                page_count=parsed.page_count,
                chunk_count=len(text_chunks),
            )

            return {
                "status": "completed",
                "document_id": document_id,
                "page_count": parsed.page_count,
                "chunk_count": len(text_chunks),
            }

        except Exception as e:
            await session.rollback()
            logger.error("document_processing_failed", document_id=document_id, error=str(e))

            async with async_session_factory() as error_session:
                error_repo = DocumentRepository(error_session)
                await error_repo.update_status(doc_uuid, DocumentStatus.FAILED, str(e))
                await error_session.commit()

            try:
                task.retry(exc=e)
            except task.MaxRetriesExceededError:
                logger.error("document_processing_max_retries", document_id=document_id)

            return {"status": "failed", "document_id": document_id, "error": str(e)}
