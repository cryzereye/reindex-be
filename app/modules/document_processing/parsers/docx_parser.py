import structlog
from docx import Document as DocxDocument

from app.modules.document_processing.exceptions import ParsingError
from app.modules.document_processing.parsers.base import DocumentParser, ParsedDocument

logger = structlog.get_logger()


class DocxParser(DocumentParser):
    def parse(self, file_path: str) -> ParsedDocument:
        try:
            doc = DocxDocument(file_path)

            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

            # Extract text from tables
            table_texts = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        table_texts.append(row_text)

            all_text = "\n\n".join(paragraphs)
            if table_texts:
                all_text += "\n\n" + "\n".join(table_texts)

            # Estimate page count from sections
            page_count = max(1, len(doc.sections))

            logger.info("docx_parsed", file_path=file_path, paragraphs=len(paragraphs), text_length=len(all_text))

            return ParsedDocument(
                text=all_text,
                page_count=page_count,
                metadata={"parser": "python-docx", "paragraph_count": len(paragraphs)},
            )

        except Exception as e:
            logger.error("docx_parse_error", file_path=file_path, error=str(e))
            raise ParsingError(f"Failed to parse DOCX: {e}") from e
