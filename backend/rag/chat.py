"""Answer a question from the documents as a stream of events."""

import logging
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import httpx
import ollama
from django.conf import settings

from rag.embeddings import EmbeddingError
from rag.ollama_client import get_client
from rag.prompts import NOT_FOUND_MESSAGE, Message, build_messages
from rag.retrieval import RetrievedChunk, retrieve

logger = logging.getLogger(__name__)

EventType = Literal["token", "sources", "done", "error"]
SNIPPET_CHARS = 320


@dataclass(frozen=True)
class ChatEvent:
    type: EventType
    data: dict[str, Any] = field(default_factory=dict)


def clean_history(history: Sequence[Any], limit: int | None = None) -> list[Message]:
    """Keep the last `limit` well-formed user/assistant turns."""
    limit = settings.CHAT_HISTORY_MESSAGES if limit is None else limit
    cleaned: list[Message] = [
        {"role": item["role"], "content": item["content"]}
        for item in history
        if isinstance(item, dict)
        and item.get("role") in ("user", "assistant")
        and isinstance(item.get("content"), str)
        and item["content"].strip()
    ]
    return cleaned[-limit:] if limit > 0 else []


def build_sources(chunks: Sequence[RetrievedChunk]) -> list[dict[str, Any]]:
    """One source per (document, page), in relevance order."""
    seen: set[tuple[str, int | None]] = set()
    sources: list[dict[str, Any]] = []
    for chunk in chunks:
        key = (chunk.document_id, chunk.page)
        if key in seen:
            continue
        seen.add(key)
        snippet = (
            chunk.text if len(chunk.text) <= SNIPPET_CHARS else chunk.text[:SNIPPET_CHARS] + "…"
        )
        sources.append(
            {
                "document_id": chunk.document_id,
                "filename": chunk.filename,
                "page": chunk.page,
                "snippet": snippet,
            }
        )
    return sources


def _describe_llm_error(exc: Exception) -> str:
    if isinstance(exc, EmbeddingError):
        return str(exc)
    if isinstance(exc, ollama.ResponseError):
        if exc.status_code == 404:
            model = settings.CHAT_MODEL
            return f"Chat model '{model}' is not installed. Run `ollama pull {model}`."
        return f"Ollama returned an error: {exc.error}"
    if isinstance(exc, (ConnectionError, httpx.HTTPError)):
        return f"Cannot reach Ollama at {settings.OLLAMA_HOST}. Is `ollama serve` running?"
    return f"Something went wrong while answering: {exc}"


def answer_stream(
    message: str,
    history: Sequence[Any] = (),
    should_stop: Callable[[], bool] = lambda: False,
) -> Iterator[ChatEvent]:
    """Yield `token` events, then one `sources` event, then `done` (or `error`)."""
    try:
        # v1: retrieve with the latest message only.
        retrieval = retrieve(message)
        logger.info("Best distance %.3f for %r", retrieval.best_distance or -1, message[:80])
        if not retrieval.relevant:
            yield ChatEvent("token", {"text": NOT_FOUND_MESSAGE})
            yield ChatEvent("sources", {"sources": []})
            yield ChatEvent("done")
            return

        messages = build_messages(message, clean_history(history), retrieval.chunks)
        stream = get_client().chat(
            model=settings.CHAT_MODEL,
            messages=messages,
            stream=True,
            think=False,  # thinking models (e.g. gemma4) are much slower with reasoning on
            options={"temperature": settings.CHAT_TEMPERATURE},
        )
        try:
            for part in stream:
                if should_stop():
                    return
                text = part.message.content or ""
                if text:
                    yield ChatEvent("token", {"text": text})
        finally:
            # Closing the HTTP stream makes Ollama stop generating right away.
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        yield ChatEvent("sources", {"sources": build_sources(retrieval.chunks)})
        yield ChatEvent("done")
    except Exception as exc:  # noqa: BLE001 - surfaced to the client as an error event
        logger.exception("Chat failed")
        yield ChatEvent("error", {"detail": _describe_llm_error(exc)})
