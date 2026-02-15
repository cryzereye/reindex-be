import structlog

from app.modules.document_processing.exceptions import ParsingError
from app.modules.document_processing.parsers.base import DocumentParser, ParsedDocument

logger = structlog.get_logger()


class TxtParser(DocumentParser):
    def parse(self, file_path: str) -> ParsedDocument:
        try:
            # Try utf-8 first, fallback to latin-1
            for encoding in ("utf-8", "latin-1"):
                try:
                    with open(file_path, encoding=encoding) as f:
                        text = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ParsingError("Unable to decode text file with supported encodings")

            logger.info("txt_parsed", file_path=file_path, text_length=len(text))

            return ParsedDocument(
                text=text,
                page_count=1,
                metadata={"parser": "text", "encoding": encoding},
            )

        except ParsingError:
            raise
        except Exception as e:
            logger.error("txt_parse_error", file_path=file_path, error=str(e))
            raise ParsingError(f"Failed to parse text file: {e}") from e
