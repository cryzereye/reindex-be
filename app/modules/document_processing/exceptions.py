from app.exceptions import AppException


class UnsupportedFormatError(AppException):
    def __init__(self, file_type: str) -> None:
        super().__init__(
            detail=f"Unsupported file format: {file_type}",
            status_code=400,
            error_code="UNSUPPORTED_FORMAT",
        )


class ParsingError(AppException):
    def __init__(self, detail: str = "Failed to parse document") -> None:
        super().__init__(detail=detail, status_code=500, error_code="PARSING_ERROR")


class DocumentNotFoundError(AppException):
    def __init__(self, document_id: str) -> None:
        super().__init__(
            detail=f"Document not found: {document_id}",
            status_code=404,
            error_code="DOCUMENT_NOT_FOUND",
        )
