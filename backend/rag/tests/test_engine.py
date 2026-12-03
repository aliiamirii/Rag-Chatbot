"""Ingestion, vector store and retrieval, with a fake embedder (no Ollama needed)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from rag.chat import build_sources, clean_history
from rag.ingestion import (
    NO_TEXT_MESSAGE,
    IngestionCancelled,
    IngestionError,
    ingest_file,
)
from rag.retrieval import RetrievedChunk, retrieve
from rag.tests.conftest import fake_embed
from rag.vectorstore import VectorStore


def _ingest(store: VectorStore, path: Path, doc_id: str, file_type: str) -> int:
    result = ingest_file(
        path,
        document_id=doc_id,
        filename=path.name,
        file_type=file_type,
        store=store,
        embedder=fake_embed,
    )
    return result.chunk_count


def test_ingest_pdf_stores_chunks_with_metadata(store: VectorStore, fixtures_dir: Path) -> None:
    result = ingest_file(
        fixtures_dir / "sample.pdf",
        document_id="doc-pdf",
        filename="sample.pdf",
        file_type="pdf",
        store=store,
        embedder=fake_embed,
    )
    assert result.page_count == 2
    assert result.chunk_count == store.count_document("doc-pdf") == 2


def test_ingest_is_idempotent(store: VectorStore, fixtures_dir: Path) -> None:
    first = _ingest(store, fixtures_dir / "sample.md", "doc-md", "text")
    second = _ingest(store, fixtures_dir / "sample.md", "doc-md", "text")
    assert first == second == store.count_document("doc-md")


def test_delete_by_document_only_removes_that_document(
    store: VectorStore, fixtures_dir: Path
) -> None:
    _ingest(store, fixtures_dir / "sample.pdf", "doc-a", "pdf")
    _ingest(store, fixtures_dir / "sample.docx", "doc-b", "docx")
    store.delete_document("doc-a")
    assert store.count_document("doc-a") == 0
    assert store.count_document("doc-b") > 0


def test_blank_pdf_fails_with_clear_message(store: VectorStore, fixtures_dir: Path) -> None:
    with pytest.raises(IngestionError, match="Scanned PDFs are not supported"):
        _ingest(store, fixtures_dir / "blank.pdf", "doc-blank", "pdf")
    assert NO_TEXT_MESSAGE.startswith("No extractable text")
    assert store.count_document("doc-blank") == 0


def test_embedding_failure_removes_partial_chunks(
    store: VectorStore, fixtures_dir: Path, settings: Any
) -> None:
    settings.EMBED_BATCH_SIZE = 1
    calls = {"n": 0}

    def flaky(texts: Sequence[str]) -> list[list[float]]:
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("boom")
        return fake_embed(texts)

    with pytest.raises(RuntimeError):
        ingest_file(
            fixtures_dir / "sample.pdf",
            document_id="doc-flaky",
            filename="sample.pdf",
            file_type="pdf",
            store=store,
            embedder=flaky,
        )
    assert store.count_document("doc-flaky") == 0


def test_cancelled_ingestion_cleans_up(store: VectorStore, fixtures_dir: Path) -> None:
    with pytest.raises(IngestionCancelled):
        ingest_file(
            fixtures_dir / "sample.pdf",
            document_id="doc-cancel",
            filename="sample.pdf",
            file_type="pdf",
            store=store,
            embedder=fake_embed,
            should_continue=lambda: False,
        )
    assert store.count_document("doc-cancel") == 0


def test_retrieve_applies_threshold(store: VectorStore, fixtures_dir: Path) -> None:
    _ingest(store, fixtures_dir / "sample.md", "doc-md", "text")
    hit = retrieve(
        "Tomatoes need about 6 to 8 hours of direct sunlight each day.",
        store=store,
        embedder=fake_embed,
        max_distance=0.5,
    )
    assert hit.relevant
    assert hit.chunks[0].filename == "sample.md"
    assert hit.chunks[0].page is None

    miss = retrieve(
        "quantum chromodynamics lattice", store=store, embedder=fake_embed, max_distance=0.1
    )
    assert not miss.relevant


def test_retrieve_on_empty_store(store: VectorStore) -> None:
    result = retrieve("anything", store=store, embedder=fake_embed)
    assert not result.relevant
    assert result.best_distance is None


def test_sources_are_deduplicated() -> None:
    chunk = RetrievedChunk("text", 0.1, "d1", "a.pdf", "pdf", 1)
    other_page = RetrievedChunk("more", 0.2, "d1", "a.pdf", "pdf", 2)
    sources = build_sources([chunk, chunk, other_page])
    assert [(s["filename"], s["page"]) for s in sources] == [("a.pdf", 1), ("a.pdf", 2)]


def test_clean_history_filters_and_limits() -> None:
    history = [
        {"role": "system", "content": "ignore me"},
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": "a1"},
        {"role": "user", "content": ""},
        "garbage",
        {"role": "user", "content": "q2"},
    ]
    assert clean_history(history, limit=2) == [
        {"role": "assistant", "content": "a1"},
        {"role": "user", "content": "q2"},
    ]
