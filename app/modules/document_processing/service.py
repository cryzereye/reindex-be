import os
from pathlib import Path
from uuid import UUID

import structlog
from fastapi import UploadFile

from app.config import Settings
from app.modules.document_processing.exceptions import DocumentNotFoundError, UnsupportedFormatError
from app.modules.document_processing.models import Document, DocumentChunk, DocumentStatus, FileType
from app.modules.document_processing.repository import ChunkRepository, DocumentRepository
from app.modules.document_processing.schemas import ChunkResponse, DocumentResponse, DocumentUploadResponse
from app.shared.chunking.base import ChunkingStrategy
from app.shared.schemas.common import PaginatedResponse, PaginationParams

logger = structlog.get_logger()

ALLOWED_EXTENSIONS = {".pdf": FileType.PDF, ".docx": FileType.DOCX, ".txt": FileType.TXT}


class DocumentService:
    def __init__(
        self,
        document_repo: DocumentRepository,
        chunk_repo: ChunkRepository,
        settings: Settings,
    ) -> None:
        self.document_repo = document_repo
        self.chunk_repo = chunk_repo
        self.settings = settings

    async def initiate_processing(self, file: UploadFile) -> DocumentUploadResponse:
        """Save uploaded file, create DB record, dispatch Celery task."""
        filename = file.filename or "unknown"
        ext = Path(filename).suffix.lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise UnsupportedFormatError(ext)

        file_type = ALLOWED_EXTENSIONS[ext]

        # Save file to upload directory
        upload_dir = Path(self.settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        content = await file.read()
        file_size = len(content)

        max_bytes = self.settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            raise UnsupportedFormatError(f"File too large: {file_size} bytes (max {max_bytes})")

        # Create document record
        document = Document(
            filename=filename,
            file_type=file_type,
            file_size_bytes=file_size,
            status=DocumentStatus.PENDING,
        )
        document = await self.document_repo.create(document)

        # Write file to disk
        file_path = upload_dir / f"{document.id}{ext}"
        file_path.write_bytes(content)
        document.file_path = str(file_path)
        await self.document_repo.update(document)

        # Dispatch Celery task
        from app.modules.document_processing.tasks import parse_and_chunk_document

        task = parse_and_chunk_document.delay(str(document.id))

        logger.info(
            "document_upload_initiated",
            document_id=str(document.id),
            filename=filename,
            file_type=file_type,
            task_id=task.id,
        )

        return DocumentUploadResponse(
            document_id=document.id,
            status=DocumentStatus.PENDING,
            task_id=task.id,
        )

    async def get_document(self, document_id: UUID) -> DocumentResponse:
        doc, chunk_count = await self.document_repo.get_with_chunk_count(document_id)
        if not doc:
            raise DocumentNotFoundError(str(document_id))
        return DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            file_type=doc.file_type,
            file_size_bytes=doc.file_size_bytes,
            status=doc.status,
            error_message=doc.error_message,
            page_count=doc.page_count,
            chunk_count=chunk_count,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        )

    async def list_documents(self, pagination: PaginationParams) -> PaginatedResponse[DocumentResponse]:
        total = await self.document_repo.count()
        documents = await self.document_repo.get_all(offset=pagination.offset, limit=pagination.per_page)
        items = []
        for doc in documents:
            chunk_count = await self.chunk_repo.count_by_document_id(doc.id)
            items.append(
                DocumentResponse(
                    id=doc.id,
                    filename=doc.filename,
                    file_type=doc.file_type,
                    file_size_bytes=doc.file_size_bytes,
                    status=doc.status,
                    error_message=doc.error_message,
                    page_count=doc.page_count,
                    chunk_count=chunk_count,
                    created_at=doc.created_at,
                    updated_at=doc.updated_at,
                )
            )
        pages = (total + pagination.per_page - 1) // pagination.per_page if total > 0 else 0
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            per_page=pagination.per_page,
            pages=pages,
        )

    async def get_chunks(self, document_id: UUID) -> list[ChunkResponse]:
        doc = await self.document_repo.get_by_id(document_id)
        if not doc:
            raise DocumentNotFoundError(str(document_id))
        chunks = await self.chunk_repo.get_by_document_id(document_id)
        return [ChunkResponse.model_validate(c) for c in chunks]

    async def delete_document(self, document_id: UUID) -> None:
        doc = await self.document_repo.get_by_id(document_id)
        if not doc:
            raise DocumentNotFoundError(str(document_id))
        # Delete file from disk
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        await self.document_repo.delete(doc)
        logger.info("document_deleted", document_id=str(document_id))
