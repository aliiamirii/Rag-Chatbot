"""Server-Sent Events helpers that stream under both WSGI (runserver) and ASGI (uvicorn)."""

import json
from collections.abc import AsyncIterator, Iterator

from asgiref.sync import sync_to_async

from rag.chat import ChatEvent


def format_event(event: ChatEvent) -> str:
    return f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


# A comment line first so proxies and the browser see the stream open immediately.
PRELUDE = ": stream open\n\n"


def sync_stream(events: Iterator[ChatEvent]) -> Iterator[str]:
    yield PRELUDE
    for event in events:
        yield format_event(event)


async def async_stream(events: Iterator[ChatEvent]) -> AsyncIterator[str]:
    """Drive the blocking generator from a worker thread, one event at a time.

    Django's ASGI handler would otherwise buffer a sync iterator completely. If the
    client disconnects, the task is cancelled and `finally` closes the generator,
    which closes the Ollama HTTP stream and stops generation.
    """
    sentinel = object()
    step = sync_to_async(next, thread_sensitive=False)
    try:
        yield PRELUDE
        while True:
            event = await step(events, sentinel)
            if event is sentinel:
                break
            yield format_event(event)  # type: ignore[arg-type]
    finally:
        await sync_to_async(events.close, thread_sensitive=False)()  # type: ignore[attr-defined]
