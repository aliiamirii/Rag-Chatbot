"""Parser registry: the only place that knows which file types exist.

To support a new file type, write a module with a class that follows
`rag.parsers.base.Parser` and add an instance to `PARSERS` below.
"""

from rag.parsers.base import ParsedPage, Parser, ParserError
from rag.parsers.docx import DocxParser
from rag.parsers.pdf import PdfParser
from rag.parsers.text import TextParser

PARSERS: tuple[Parser, ...] = (PdfParser(), DocxParser(), TextParser())

_BY_TYPE: dict[str, Parser] = {p.file_type: p for p in PARSERS}
_BY_EXTENSION: dict[str, Parser] = {ext: p for p in PARSERS for ext in p.extensions}


def file_types() -> list[str]:
    return list(_BY_TYPE)


def file_type_choices() -> list[tuple[str, str]]:
    return [(p.file_type, p.label) for p in PARSERS]


def get_parser(file_type: str) -> Parser:
    try:
        return _BY_TYPE[file_type]
    except KeyError:
        raise ParserError(f"Unsupported file type: {file_type}") from None


def parser_for_extension(extension: str) -> Parser | None:
    return _BY_EXTENSION.get(extension.lower())


def all_extensions() -> list[str]:
    return list(_BY_EXTENSION)


__all__ = [
    "PARSERS",
    "ParsedPage",
    "Parser",
    "ParserError",
    "all_extensions",
    "file_type_choices",
    "file_types",
    "get_parser",
    "parser_for_extension",
]
