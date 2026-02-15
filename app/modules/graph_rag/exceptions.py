from app.exceptions import AppException


class GraphRAGError(AppException):
    def __init__(self, detail: str = "Graph RAG operation failed") -> None:
        super().__init__(detail=detail, status_code=500, error_code="GRAPH_RAG_ERROR")


class EntityNotFoundError(AppException):
    def __init__(self, entity_id: str) -> None:
        super().__init__(
            detail=f"Entity not found: {entity_id}",
            status_code=404,
            error_code="ENTITY_NOT_FOUND",
        )
