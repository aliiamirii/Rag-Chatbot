from pathlib import Path

import pytest

from rag.vectorstore import VectorStore


@pytest.fixture
def store(tmp_path: Path) -> VectorStore:
    return VectorStore(tmp_path / "chroma", "test_collection")
