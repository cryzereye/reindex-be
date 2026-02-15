from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.modules.document_processing.models import DocumentStatus, FileType


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    status: DocumentStatus
    task_id: str


class DocumentResponse(BaseModel):
    id: UUID
    filename: str
    file_type: FileType
    file_size_bytes: int
    status: DocumentStatus
    error_message: str | None = None
    page_count: int | None = None
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    created_at: datetime

    model_config = {"from_attributes": True}
