from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from rag.parsers.base import ParsedPage, ParserError


class PdfParser:
    file_type = "pdf"
    label = "PDF"
    extensions = (".pdf",)

    def signature_ok(self, head: bytes) -> bool:
        # The spec allows a little junk before the header; real files start with it.
        return b"%PDF" in head[:1024]

    def parse(self, path: Path) -> list[ParsedPage]:
        try:
            reader = PdfReader(path)
            if reader.is_encrypted and not reader.decrypt(""):
                raise ParserError("This PDF is password-protected.")
            return [
                ParsedPage(text=page.extract_text() or "", page_number=index + 1)
                for index, page in enumerate(reader.pages)
            ]
        except ParserError:
            raise
        except (PdfReadError, ValueError, KeyError) as exc:
            raise ParserError(f"Could not read the PDF: {exc}") from exc
