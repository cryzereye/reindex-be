from uuid import uuid4

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = structlog.get_logger()


class AppException(Exception):
    def __init__(self, detail: str, status_code: int = 500, error_code: str = "INTERNAL_ERROR") -> None:
        self.detail = detail
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(detail)


class NotFoundError(AppException):
    def __init__(self, detail: str = "Resource not found") -> None:
        super().__init__(detail=detail, status_code=404, error_code="NOT_FOUND")


class ValidationError(AppException):
    def __init__(self, detail: str = "Validation failed") -> None:
        super().__init__(detail=detail, status_code=422, error_code="VALIDATION_ERROR")


class ExternalServiceError(AppException):
    def __init__(self, detail: str = "External service unavailable") -> None:
        super().__init__(detail=detail, status_code=502, error_code="EXTERNAL_SERVICE_ERROR")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        correlation_id = str(uuid4())
        logger.error(
            "app_exception",
            detail=exc.detail,
            error_code=exc.error_code,
            status_code=exc.status_code,
            correlation_id=correlation_id,
            path=str(request.url),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "error_code": exc.error_code,
                "correlation_id": correlation_id,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        correlation_id = str(uuid4())
        logger.exception(
            "unhandled_exception",
            error=str(exc),
            correlation_id=correlation_id,
            path=str(request.url),
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "error_code": "INTERNAL_ERROR",
                "correlation_id": correlation_id,
            },
        )
