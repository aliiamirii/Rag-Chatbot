import zipfile
from pathlib import Path

import docx
from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph

from rag.parsers.base import ParsedPage, ParserError


def _table_text(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells]
        # Merged cells repeat; drop consecutive duplicates.
        deduped = [c for i, c in enumerate(cells) if c and (i == 0 or c != cells[i - 1])]
        if deduped:
            rows.append(" | ".join(deduped))
    return "\n".join(rows)


def _body_blocks(document: DocxDocument) -> list[str]:
    """Paragraphs and tables in document order."""
    blocks: list[str] = []
    for item in document.iter_inner_content():
        if isinstance(item, Paragraph):
            text = item.text.strip()
        elif isinstance(item, Table):
            text = _table_text(item)
        else:  # pragma: no cover - future python-docx block types
            continue
        if text:
            blocks.append(text)
    return blocks


class DocxParser:
    file_type = "docx"
    label = "Word"
    extensions = (".docx",)

    def signature_ok(self, head: bytes) -> bool:
        return head.startswith(b"PK\x03\x04")  # .docx is a zip archive

    def parse(self, path: Path) -> list[ParsedPage]:
        try:
            document = docx.Document(str(path))
        except (zipfile.BadZipFile, KeyError, ValueError) as exc:
            raise ParserError(f"Could not read the Word file: {exc}") from exc
        # Word files have no fixed pages, so the whole body is one "page".
        return [ParsedPage(text="\n\n".join(_body_blocks(document)), page_number=None)]
