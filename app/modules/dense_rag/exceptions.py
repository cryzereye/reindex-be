from app.exceptions import AppException


class DenseRAGError(AppException):
    def __init__(self, detail: str = "Dense RAG operation failed") -> None:
        super().__init__(detail=detail, status_code=500, error_code="DENSE_RAG_ERROR")


class CollectionNotFoundError(AppException):
    def __init__(self, collection: str) -> None:
        super().__init__(
            detail=f"Qdrant collection not found: {collection}",
            status_code=404,
            error_code="COLLECTION_NOT_FOUND",
        )
