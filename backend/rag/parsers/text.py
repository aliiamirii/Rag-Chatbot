from pathlib import Path

from rag.parsers.base import ParsedPage

_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")


def _decode(raw: bytes) -> str:
    if raw.startswith(_UTF16_BOMS):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        # cp1252 maps almost every byte; fall back to lossy UTF-8 if it does not.
        try:
            return raw.decode("cp1252")
        except UnicodeDecodeError:
            return raw.decode("utf-8", errors="replace")


class TextParser:
    file_type = "text"
    label = "Text / Markdown"
    extensions = (".txt", ".md")

    def signature_ok(self, head: bytes) -> bool:
        # Plain text has no magic number; reject obvious binaries (NUL bytes),
        # except UTF-16 which legitimately contains them after its BOM.
        return head.startswith(_UTF16_BOMS) or b"\x00" not in head

    def parse(self, path: Path) -> list[ParsedPage]:
        return [ParsedPage(text=_decode(path.read_bytes()), page_number=None)]
