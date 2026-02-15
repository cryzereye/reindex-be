import asyncio

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_app_settings, get_db
from app.modules.cag.dependencies import get_cag_service
from app.modules.cag.schemas import CAGQueryRequest
from app.modules.cag.service import CAGService
from app.modules.dense_rag.dependencies import get_dense_rag_service
from app.modules.dense_rag.schemas import DenseQueryRequest
from app.modules.dense_rag.service import DenseRAGService
from app.modules.graph_rag.dependencies import get_graph_rag_service
from app.modules.graph_rag.schemas import GraphQueryRequest
from app.modules.graph_rag.service import GraphRAGService
from app.modules.hybrid_rag.dependencies import get_hybrid_rag_service
from app.modules.hybrid_rag.schemas import HybridQueryRequest
from app.modules.hybrid_rag.service import HybridRAGService
from app.shared.schemas.query import QueryRequest, QueryResponse, QueryStrategy

logger = structlog.get_logger()

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def unified_query(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> QueryResponse:
    """Unified query endpoint — dispatches to the appropriate strategy module."""
    strategy = request.strategy

    if strategy == QueryStrategy.CAG:
        service = await get_cag_service(db=db, settings=settings)
        return await service.query(
            CAGQueryRequest(query=request.query, top_k=request.top_k)
        )

    elif strategy == QueryStrategy.DENSE:
        service = await get_dense_rag_service(db=db, settings=settings)
        return await service.query(
            DenseQueryRequest(query=request.query, top_k=request.top_k)
        )

    elif strategy == QueryStrategy.HYBRID:
        service = await get_hybrid_rag_service(db=db, settings=settings)
        return await service.query(
            HybridQueryRequest(query=request.query, top_k=request.top_k)
        )

    elif strategy == QueryStrategy.GRAPH:
        service = await get_graph_rag_service(db=db, settings=settings)
        return await service.query(
            GraphQueryRequest(query=request.query)
        )

    # Unreachable — QueryStrategy enum enforces valid values
    raise ValueError(f"Unknown strategy: {strategy}")


@router.post("/query/multi", response_model=list[QueryResponse])
async def multi_strategy_query(
    request: QueryRequest,
    strategies: list[QueryStrategy] | None = None,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[QueryResponse]:
    """Query multiple strategies in parallel using TaskGroup.

    Returns a list of responses, one per strategy.
    """
    target_strategies = strategies or [QueryStrategy.DENSE, QueryStrategy.HYBRID]
    results: dict[QueryStrategy, QueryResponse] = {}

    async with asyncio.TaskGroup() as tg:
        for strat in target_strategies:
            async def run_strategy(s: QueryStrategy = strat) -> None:
                sub_request = QueryRequest(query=request.query, strategy=s, top_k=request.top_k)
                resp = await unified_query(sub_request, db=db, settings=settings)
                results[s] = resp

            tg.create_task(run_strategy())

    return [results[s] for s in target_strategies if s in results]
