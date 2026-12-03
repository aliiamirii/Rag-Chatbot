"""Similarity search with a relevance threshold."""

from dataclasses import dataclass

from django.conf import settings

from rag.embeddings import Embedder, embed_texts
from rag.vectorstore import VectorStore, get_store


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    distance: float
    document_id: str
    filename: str
    file_type: str
    page: int | None


@dataclass(frozen=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]  # only chunks within the threshold, best first
    best_distance: float | None  # None when the store is empty

    @property
    def relevant(self) -> bool:
        return bool(self.chunks)


def retrieve(
    query: str,
    *,
    top_k: int | None = None,
    max_distance: float | None = None,
    store: VectorStore | None = None,
    embedder: Embedder | None = None,
) -> RetrievalResult:
    top_k = top_k or settings.TOP_K
    max_distance = settings.MAX_DISTANCE if max_distance is None else max_distance
    store = store or get_store()
    embedder = embedder or embed_texts

    hits = store.query(embedder([query])[0], top_k)
    chunks = [
        RetrievedChunk(
            text=hit.text,
            distance=hit.distance,
            document_id=str(hit.metadata.get("document_id", "")),
            filename=str(hit.metadata.get("filename", "unknown")),
            file_type=str(hit.metadata.get("file_type", "")),
            page=int(hit.metadata["page"]) if "page" in hit.metadata else None,
        )
        for hit in hits
        # Drop weak matches so they neither reach the prompt nor appear as sources.
        if hit.distance <= max_distance
    ]
    return RetrievalResult(
        chunks=chunks, best_distance=min((h.distance for h in hits), default=None)
    )
