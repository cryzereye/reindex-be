from fastapi import APIRouter, Depends

from app.modules.cag.dependencies import get_cag_service
from app.modules.cag.schemas import CAGQueryRequest, CacheStats
from app.modules.cag.service import CAGService
from app.shared.schemas.common import StatusResponse
from app.shared.schemas.query import QueryResponse

router = APIRouter()


@router.post("/cag", response_model=QueryResponse)
async def cag_query(
    request: CAGQueryRequest,
    service: CAGService = Depends(get_cag_service),
) -> QueryResponse:
    return await service.query(request)


@router.get("/cag/stats", response_model=CacheStats)
async def cag_stats(
    service: CAGService = Depends(get_cag_service),
) -> CacheStats:
    return await service.get_stats()


@router.delete("/cag/cache", response_model=StatusResponse)
async def clear_cag_cache(
    service: CAGService = Depends(get_cag_service),
) -> StatusResponse:
    count = await service.clear_cache()
    return StatusResponse(status="ok", message=f"Cleared {count} cache entries")
