from fastapi import APIRouter, Depends

from app.modules.dense_rag.dependencies import get_dense_rag_service
from app.modules.dense_rag.schemas import DenseIndexRequest, DenseQueryRequest
from app.modules.dense_rag.service import DenseRAGService
from app.shared.schemas.query import QueryResponse

router = APIRouter()


@router.post("/dense", response_model=QueryResponse)
async def dense_query(
    request: DenseQueryRequest,
    service: DenseRAGService = Depends(get_dense_rag_service),
) -> QueryResponse:
    return await service.query(request)


@router.post("/dense/index")
async def index_dense(
    request: DenseIndexRequest,
    service: DenseRAGService = Depends(get_dense_rag_service),
) -> dict[str, object]:
    return await service.index_documents(request)
