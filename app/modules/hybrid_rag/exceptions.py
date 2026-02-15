from app.exceptions import AppException


class HybridRAGError(AppException):
    def __init__(self, detail: str = "Hybrid RAG operation failed") -> None:
        super().__init__(detail=detail, status_code=500, error_code="HYBRID_RAG_ERROR")
