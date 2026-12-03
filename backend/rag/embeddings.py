"""Thin wrapper around `ollama.embed` with readable errors."""

from collections.abc import Callable, Sequence

import httpx
import ollama
from django.conf import settings

from rag.ollama_client import get_embed_client

Embedder = Callable[[Sequence[str]], list[list[float]]]


class EmbeddingError(Exception):
    """User-readable embedding failure."""


def _describe(exc: Exception) -> str:
    if isinstance(exc, ollama.ResponseError):
        if exc.status_code == 404:
            model = settings.EMBED_MODEL
            return f"Embedding model '{model}' is not installed. Run `ollama pull {model}`."
        return f"Ollama returned an error: {exc.error}"
    if isinstance(exc, httpx.TimeoutException):
        return (
            f"Ollama did not respond within {settings.EMBED_TIMEOUT:.0f} seconds while embedding. "
            "It may be overloaded or restarting; try again."
        )
    if isinstance(exc, (ConnectionError, httpx.HTTPError)):
        return f"Cannot reach Ollama at {settings.OLLAMA_HOST}. Is `ollama serve` running?"
    return f"Embedding failed: {exc}"


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    """Embed a batch of texts. Callers are responsible for batching large inputs."""
    if not texts:
        return []
    attempts = 2  # one retry for transient failures (Ollama restarting, model swapping)
    for attempt in range(1, attempts + 1):
        try:
            response = get_embed_client().embed(
                model=settings.EMBED_MODEL, input=list(texts), truncate=True
            )
            break
        except (httpx.TimeoutException, httpx.TransportError, ConnectionError) as exc:
            if attempt == attempts:
                raise EmbeddingError(_describe(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - translated into a readable message
            raise EmbeddingError(_describe(exc)) from exc
    embeddings = [list(vector) for vector in response.embeddings]
    if len(embeddings) != len(texts):
        raise EmbeddingError("Ollama returned the wrong number of embeddings.")
    return embeddings


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
