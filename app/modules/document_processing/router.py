from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile

from app.modules.document_processing.dependencies import get_document_service
from app.modules.document_processing.schemas import ChunkResponse, DocumentResponse, DocumentUploadResponse
from app.modules.document_processing.service import DocumentService
from app.shared.schemas.common import PaginatedResponse, PaginationParams, StatusResponse

router = APIRouter()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    file: UploadFile,
    service: DocumentService = Depends(get_document_service),
) -> DocumentUploadResponse:
    return await service.initiate_processing(file)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    service: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    return await service.get_document(document_id)


@router.get("", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    service: DocumentService = Depends(get_document_service),
) -> PaginatedResponse[DocumentResponse]:
    return await service.list_documents(PaginationParams(page=page, per_page=per_page))


@router.get("/{document_id}/chunks", response_model=list[ChunkResponse])
async def get_document_chunks(
    document_id: UUID,
    service: DocumentService = Depends(get_document_service),
) -> list[ChunkResponse]:
    return await service.get_chunks(document_id)


@router.delete("/{document_id}", response_model=StatusResponse)
async def delete_document(
    document_id: UUID,
    service: DocumentService = Depends(get_document_service),
) -> StatusResponse:
    await service.delete_document(document_id)
    return StatusResponse(status="ok", message="Document deleted")
