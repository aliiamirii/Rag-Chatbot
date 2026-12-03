from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from rag import vectorstore
from rag.tests.fakes import fake_embed

FIXTURES = Path(__file__).parent / "rag" / "tests" / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def isolated_rag(tmp_path: Path, settings: Any, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Temp media + Chroma, fake embeddings, and ingestion run inline."""
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.INGESTION_RUN_SYNC = True
    monkeypatch.setattr("rag.ingestion.embed_texts", fake_embed)
    monkeypatch.setattr("rag.retrieval.embed_texts", fake_embed)
    monkeypatch.setattr(
        vectorstore, "_store", vectorstore.VectorStore(tmp_path / "chroma", "tests")
    )
    yield
