"""parse -> chunk -> embed -> store. Pure engine code; no Django models here."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from itertools import batched
from pathlib import Path

from django.conf import settings

from rag.chunking import Chunk, chunk_pages
from rag.embeddings import Embedder, embed_texts
from rag.parsers import get_parser
from rag.vectorstore import StoredChunk, VectorStore, get_store

logger = logging.getLogger(__name__)

NO_TEXT_MESSAGE = "No extractable text. Scanned PDFs are not supported yet."


class IngestionError(Exception):
    """User-readable ingestion failure."""


class IngestionCancelled(Exception):
    """The document was deleted while it was being ingested."""


@dataclass(frozen=True)
class IngestionResult:
    chunk_count: int
    page_count: int | None


def chunk_id(document_id: str, index: int) -> str:
    return f"{document_id}:{index}"


def _metadata(
    chunk: Chunk, document_id: str, filename: str, file_type: str
) -> dict[str, str | int]:
    metadata: dict[str, str | int] = {
        "document_id": document_id,
        "filename": filename,
        "file_type": file_type,
        "chunk_index": chunk.index,
    }
    if chunk.page_number is not None:
        metadata["page"] = chunk.page_number
    return metadata


def ingest_file(
    path: Path,
    *,
    document_id: str,
    filename: str,
    file_type: str,
    store: VectorStore | None = None,
    embedder: Embedder | None = None,
    should_continue: Callable[[], bool] = lambda: True,
) -> IngestionResult:
    """Index one file. Idempotent: existing chunks for the document are replaced.

    Raises `IngestionError`/`ParserError`/`EmbeddingError` with readable messages and
    `IngestionCancelled` if `should_continue` turns false. Partial chunks are removed
    on any failure.
    """
    store = store or get_store()
    embedder = embedder or embed_texts
    pages = get_parser(file_type).parse(path)
    if not any(page.text.strip() for page in pages):
        raise IngestionError(NO_TEXT_MESSAGE)

    chunks = chunk_pages(pages, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
    if not chunks:
        raise IngestionError(NO_TEXT_MESSAGE)
    paged = all(page.page_number is not None for page in pages)
    page_count = len(pages) if paged else None

    store.delete_document(document_id)  # makes re-runs safe
    try:
        for batch in batched(chunks, settings.EMBED_BATCH_SIZE, strict=False):
            if not should_continue():
                raise IngestionCancelled(document_id)
            vectors = embedder([c.text for c in batch])
            store.upsert(
                [
                    StoredChunk(
                        id=chunk_id(document_id, c.index),
                        text=c.text,
                        embedding=vector,
                        metadata=_metadata(c, document_id, filename, file_type),
                    )
                    for c, vector in zip(batch, vectors, strict=True)
                ]
            )
        if not should_continue():
            raise IngestionCancelled(document_id)
    except BaseException:
        store.delete_document(document_id)
        raise

    logger.info("Ingested %s: %d chunks", filename, len(chunks))
    return IngestionResult(chunk_count=len(chunks), page_count=page_count)
