from app.exceptions import AppException


class CacheError(AppException):
    def __init__(self, detail: str = "Cache operation failed") -> None:
        super().__init__(detail=detail, status_code=500, error_code="CACHE_ERROR")
