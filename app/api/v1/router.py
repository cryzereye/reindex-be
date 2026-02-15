from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.query import router as query_router
from app.modules.cag.router import router as cag_router
from app.modules.dense_rag.router import router as dense_router
from app.modules.document_processing.router import router as document_router
from app.modules.graph_rag.router import router as graph_router
from app.modules.hybrid_rag.router import router as hybrid_router

api_router = APIRouter(prefix="/api/v1")

# Core endpoints
api_router.include_router(health_router, tags=["health"])
api_router.include_router(query_router, tags=["query"])

# Module endpoints
api_router.include_router(document_router, prefix="/documents", tags=["documents"])
api_router.include_router(cag_router, prefix="/query", tags=["cag"])
api_router.include_router(dense_router, prefix="/query", tags=["dense-rag"])
api_router.include_router(hybrid_router, prefix="/query", tags=["hybrid-rag"])
api_router.include_router(graph_router, tags=["graph-rag"])
