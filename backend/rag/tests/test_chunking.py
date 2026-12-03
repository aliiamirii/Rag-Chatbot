import pytest

from rag.chunking import chunk_pages, normalize_text, split_text
from rag.parsers import ParsedPage


def test_short_text_is_one_chunk() -> None:
    assert split_text("Hello world.", 600, 100) == ["Hello world."]


def test_empty_text_has_no_chunks() -> None:
    assert split_text("  \n\n  ", 600, 100) == []


def test_chunks_respect_size_limit() -> None:
    text = " ".join(f"Sentence number {i} talks about something." for i in range(300))
    chunks = split_text(text, 600, 100)
    assert len(chunks) > 1
    assert all(len(c) <= 600 for c in chunks)


def test_long_unbroken_text_is_hard_split() -> None:
    chunks = split_text("x" * 1500, 600, 100)
    assert all(len(c) <= 600 for c in chunks)
    assert "".join(chunks).count("x") >= 1500


def test_prefers_paragraph_boundaries() -> None:
    para_a = "A" * 400
    para_b = "B" * 400
    chunks = split_text(f"{para_a}\n\n{para_b}", 600, 100)
    assert chunks == [para_a, para_b]


def test_consecutive_chunks_overlap() -> None:
    sentences = [f"Fact {i} is here." for i in range(200)]
    chunks = split_text(" ".join(sentences), 200, 50)
    for previous, current in zip(chunks, chunks[1:], strict=False):
        first_sentence = current.split(".")[0]
        assert first_sentence in previous, "next chunk should start with overlap"


def test_invalid_settings_are_rejected() -> None:
    with pytest.raises(ValueError):
        split_text("abc", 100, 100)
    with pytest.raises(ValueError):
        split_text("abc", 0, 0)


def test_normalize_collapses_whitespace() -> None:
    assert normalize_text("a  \t b\r\n\n\n\nc ") == "a b\n\nc"


def test_chunk_pages_keeps_page_numbers_and_indexes() -> None:
    pages = [ParsedPage("first page " * 100, 1), ParsedPage("second page", 2)]
    chunks = chunk_pages(pages, 300, 50)
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
    assert [c.index for c in chunks] == list(range(len(chunks)))
