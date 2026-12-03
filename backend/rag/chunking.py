"""Recursive character splitter that prefers paragraph and sentence boundaries."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from rag.parsers import ParsedPage

# Tried in order: paragraphs, lines, sentences, words, then raw characters.
SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", "")


@dataclass(frozen=True)
class Chunk:
    text: str
    page_number: int | None
    index: int  # position of the chunk within its document


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t\f\v ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_keep_separator(text: str, separator: str) -> list[str]:
    parts = text.split(separator)
    return [p + separator for p in parts[:-1]] + [parts[-1]]


def _split_recursive(text: str, size: int, separators: tuple[str, ...]) -> list[str]:
    """Break text into pieces no longer than `size`, cutting at the coarsest separator."""
    if len(text) <= size:
        return [text]
    for position, separator in enumerate(separators):
        if separator == "":
            return [text[i : i + size] for i in range(0, len(text), size)]
        if separator in text:
            pieces: list[str] = []
            for part in _split_keep_separator(text, separator):
                if not part:
                    continue
                if len(part) <= size:
                    pieces.append(part)
                else:
                    pieces.extend(_split_recursive(part, size, separators[position + 1 :]))
            return pieces
    return [text]  # unreachable: "" is always the last separator


def _merge(pieces: list[str], size: int, overlap: int) -> list[str]:
    """Greedily pack pieces into chunks, carrying `overlap` characters forward."""
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for piece in pieces:
        if current and length + len(piece) > size:
            chunks.append("".join(current).strip())
            # Keep trailing pieces (whole) as overlap while they fit.
            while current and (length > overlap or length + len(piece) > size):
                length -= len(current[0])
                current.pop(0)
        current.append(piece)
        length += len(piece)
    if current:
        chunks.append("".join(current).strip())
    return [c for c in chunks if c]


def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size")
    text = normalize_text(text)
    if not text:
        return []
    return _merge(_split_recursive(text, chunk_size, SEPARATORS), chunk_size, chunk_overlap)


def chunk_pages(pages: Iterable[ParsedPage], chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        for text in split_text(page.text, chunk_size, chunk_overlap):
            chunks.append(Chunk(text=text, page_number=page.page_number, index=len(chunks)))
    return chunks
