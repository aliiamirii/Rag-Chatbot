import hashlib
from collections.abc import Sequence
from pathlib import Path

import pytest

from rag.vectorstore import VectorStore

FIXTURES = Path(__file__).parent / "fixtures"


def fake_embed(texts: Sequence[str]) -> list[list[float]]:
    """Deterministic bag-of-words embedding so tests never need Ollama."""
    vectors = []
    for text in texts:
        vector = [0.0] * 64
        for word in text.lower().split():
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
        vector[0] += 0.01  # never all-zero
        vectors.append(vector)
    return vectors


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def store(tmp_path: Path) -> VectorStore:
    return VectorStore(tmp_path / "chroma", "test_collection")
