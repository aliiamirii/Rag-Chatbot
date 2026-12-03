"""ChromaDB wrapper: add chunks, delete by document, similarity query."""

import os
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# No telemetry: must be set before chromadb is imported anywhere.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb  # noqa: E402
from django.conf import settings  # noqa: E402


@dataclass(frozen=True)
class StoredChunk:
    id: str
    text: str
    embedding: list[float]
    metadata: dict[str, str | int]


@dataclass(frozen=True)
class QueryHit:
    id: str
    text: str
    distance: float  # cosine distance: 0 = identical, 2 = opposite
    metadata: dict[str, Any]


class VectorStore:
    def __init__(self, path: Path, collection_name: str) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(path), settings=chromadb.Settings(anonymized_telemetry=False)
        )
        self._collection = self._client.get_or_create_collection(
            collection_name,
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,  # we always pass our own embeddings
        )

    def upsert(self, chunks: Sequence[StoredChunk]) -> None:
        if not chunks:
            return
        self._collection.upsert(
            ids=[c.id for c in chunks],
            embeddings=[c.embedding for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[c.metadata for c in chunks],
        )

    def delete_document(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})

    def count_document(self, document_id: str) -> int:
        result = self._collection.get(where={"document_id": document_id}, include=[])
        return len(result["ids"])

    def count(self) -> int:
        return self._collection.count()

    def query(self, embedding: Sequence[float], top_k: int) -> list[QueryHit]:
        if self.count() == 0:
            return []
        result = self._collection.query(
            query_embeddings=[list(embedding)],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        ids = result["ids"][0]
        documents = (result["documents"] or [[]])[0]
        metadatas = (result["metadatas"] or [[]])[0]
        distances = (result["distances"] or [[]])[0]
        return [
            QueryHit(id=i, text=d or "", distance=float(dist), metadata=dict(m or {}))
            for i, d, m, dist in zip(ids, documents, metadatas, distances, strict=True)
        ]


_store: VectorStore | None = None
_lock = threading.Lock()


def get_store() -> VectorStore:
    """Process-wide store, created lazily and shared by request and worker threads."""
    global _store
    with _lock:
        if _store is None:
            _store = VectorStore(Path(settings.CHROMA_DIR), settings.CHROMA_COLLECTION)
        return _store
