from concurrent.futures import ThreadPoolExecutor

import fitz  # PyMuPDF
import structlog

from app.modules.document_processing.exceptions import ParsingError
from app.modules.document_processing.parsers.base import DocumentParser, ParsedDocument

logger = structlog.get_logger()


def _extract_page_text(page_data: tuple[int, bytes]) -> tuple[int, str]:
    """Extract text from a single PDF page. Designed for parallel execution."""
    page_num, pdf_bytes = page_data
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[page_num]
    text = page.get_text()
    doc.close()
    return page_num, text


class PDFParser(DocumentParser):
    def parse(self, file_path: str) -> ParsedDocument:
        try:
            doc = fitz.open(file_path)
            page_count = len(doc)
            pdf_bytes = open(file_path, "rb").read()

            if page_count <= 5:
                # Small docs: parse sequentially
                pages_text = []
                for page in doc:
                    pages_text.append(page.get_text())
                doc.close()
            else:
                # Large docs: parse pages in parallel via ThreadPoolExecutor
                doc.close()
                page_data = [(i, pdf_bytes) for i in range(page_count)]

                with ThreadPoolExecutor(max_workers=min(8, page_count)) as executor:
                    results = list(executor.map(_extract_page_text, page_data))

                # Sort by page number and extract text
                results.sort(key=lambda x: x[0])
                pages_text = [text for _, text in results]

            full_text = "\n\n".join(pages_text)
            logger.info("pdf_parsed", file_path=file_path, page_count=page_count, text_length=len(full_text))

            return ParsedDocument(
                text=full_text,
                page_count=page_count,
                metadata={"parser": "pymupdf"},
            )

        except Exception as e:
            logger.error("pdf_parse_error", file_path=file_path, error=str(e))
            raise ParsingError(f"Failed to parse PDF: {e}") from e
