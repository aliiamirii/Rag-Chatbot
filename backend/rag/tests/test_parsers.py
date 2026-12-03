from pathlib import Path

import pytest

from rag.parsers import (
    ParserError,
    all_extensions,
    file_types,
    get_parser,
    parser_for_extension,
)


def test_registry_maps_extensions_to_types() -> None:
    assert set(file_types()) == {"pdf", "docx", "text"}
    assert set(all_extensions()) == {".pdf", ".docx", ".txt", ".md"}
    assert parser_for_extension(".MD").file_type == "text"  # type: ignore[union-attr]
    assert parser_for_extension(".exe") is None
    with pytest.raises(ParserError):
        get_parser("xlsx")


def test_pdf_parser_returns_numbered_pages(fixtures_dir: Path) -> None:
    pages = get_parser("pdf").parse(fixtures_dir / "sample.pdf")
    assert [p.page_number for p in pages] == [1, 2]
    assert "47 minutes" in pages[0].text
    assert "90 minutes" in pages[1].text


def test_pdf_without_text_yields_empty_pages(fixtures_dir: Path) -> None:
    pages = get_parser("pdf").parse(fixtures_dir / "blank.pdf")
    assert len(pages) == 1
    assert pages[0].text.strip() == ""


def test_broken_pdf_raises_readable_error(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4 this is not really a pdf")
    with pytest.raises(ParserError, match="Could not read the PDF"):
        get_parser("pdf").parse(broken)


def test_docx_parser_reads_paragraphs_and_tables(fixtures_dir: Path) -> None:
    pages = get_parser("docx").parse(fixtures_dir / "sample.docx")
    assert len(pages) == 1
    assert pages[0].page_number is None
    text = pages[0].text
    assert "Office Handbook" in text
    assert "12:00 and 14:00" in text
    assert "Orion | 12 people" in text


def test_text_parser_reads_markdown_and_legacy_encodings(fixtures_dir: Path) -> None:
    md = get_parser("text").parse(fixtures_dir / "sample.md")
    assert "Tomatoes need about 6 to 8 hours" in md[0].text
    txt = get_parser("text").parse(fixtures_dir / "sample.txt")
    assert "Café opening hours" in txt[0].text


@pytest.mark.parametrize(
    ("file_type", "head", "ok"),
    [
        ("pdf", b"%PDF-1.7\n...", True),
        ("pdf", b"PK\x03\x04", False),
        ("docx", b"PK\x03\x04rest", True),
        ("docx", b"%PDF-1.7", False),
        ("text", b"hello world", True),
        ("text", b"\x7fELF\x00\x00", False),
    ],
)
def test_signature_checks(file_type: str, head: bytes, ok: bool) -> None:
    assert get_parser(file_type).signature_ok(head) is ok
