"""Server-Sent Events helpers that stream under both WSGI (runserver) and ASGI (uvicorn)."""

import asyncio
import json
import logging
import threading
from collections.abc import AsyncIterator, Callable, Iterator

from rag.chat import ChatEvent

logger = logging.getLogger(__name__)

# A comment line first so proxies and the browser see the stream open immediately.
PRELUDE = ": stream open\n\n"

# Builds the event iterator; receives a `should_stop` callable it must honour.
EventFactory = Callable[[Callable[[], bool]], Iterator[ChatEvent]]


def format_event(event: ChatEvent) -> str:
    return f"event: {event.type}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


def sync_stream(make_events: EventFactory) -> Iterator[str]:
    """WSGI: Django iterates this in the request thread and closes it on disconnect."""
    yield PRELUDE
    for event in make_events(lambda: False):
        yield format_event(event)


async def async_stream(make_events: EventFactory) -> AsyncIterator[str]:
    """ASGI: run the blocking generator in its own thread and relay events via a queue.

    Django's ASGI handler would buffer a sync iterator completely, so this must be
    async. When the client disconnects, Django cancels this coroutine; `finally` sets
    the stop flag, the producer notices between tokens, and closing the Ollama
    stream stops generation. The generator is only ever touched by its own thread.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[ChatEvent | None] = asyncio.Queue()
    stop = threading.Event()

    def put(item: ChatEvent | None) -> None:
        try:
            loop.call_soon_threadsafe(queue.put_nowait, item)
        except RuntimeError:  # event loop already closed
            stop.set()

    def produce() -> None:
        events = make_events(stop.is_set)
        try:
            for event in events:
                if stop.is_set():
                    break
                put(event)
        except Exception:  # pragma: no cover - answer_stream already reports errors
            logger.exception("Chat stream producer failed")
        finally:
            close = getattr(events, "close", None)
            if callable(close):
                close()  # runs the generator's cleanup (closes the Ollama stream)
            put(None)

    threading.Thread(target=produce, name="chat-stream", daemon=True).start()
    try:
        yield PRELUDE
        while (event := await queue.get()) is not None:
            yield format_event(event)
    finally:
        stop.set()
