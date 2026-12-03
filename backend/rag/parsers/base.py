"""Parser contract shared by every file-type parser."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class ParsedPage:
    text: str
    page_number: int | None  # 1-based for paged formats, None otherwise


class ParserError(Exception):
    """Raised with a user-readable message when a file cannot be parsed."""


class Parser(Protocol):
    file_type: str  # stable id stored in the DB, e.g. "pdf"
    label: str  # human label, e.g. "PDF"
    extensions: tuple[str, ...]  # lowercase, with leading dot

    def signature_ok(self, head: bytes) -> bool:
        """Cheap check on the first bytes of the file (magic number)."""
        ...

    def parse(self, path: Path) -> list[ParsedPage]: ...
