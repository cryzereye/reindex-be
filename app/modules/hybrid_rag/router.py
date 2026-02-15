from fastapi import APIRouter, Depends

from app.modules.hybrid_rag.dependencies import get_hybrid_rag_service
from app.modules.hybrid_rag.schemas import HybridIndexRequest, HybridQueryRequest
from app.modules.hybrid_rag.service import HybridRAGService
from app.shared.schemas.query import QueryResponse

router = APIRouter()


@router.post("/hybrid", response_model=QueryResponse)
async def hybrid_query(
    request: HybridQueryRequest,
    service: HybridRAGService = Depends(get_hybrid_rag_service),
) -> QueryResponse:
    return await service.query(request)


@router.post("/hybrid/index")
async def index_hybrid(
    request: HybridIndexRequest,
    service: HybridRAGService = Depends(get_hybrid_rag_service),
) -> dict[str, object]:
    return await service.index_documents(request)
