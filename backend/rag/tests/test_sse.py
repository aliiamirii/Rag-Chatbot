"""The ASGI streaming path (the Django test client only exercises WSGI)."""

import asyncio
import threading
import time
from collections.abc import Callable, Iterator

from rag.chat import ChatEvent
from rag.sse import PRELUDE, async_stream, format_event, sync_stream


def _events(n: int, delay: float = 0.0, log: list[str] | None = None) -> Callable:
    def make(should_stop: Callable[[], bool]) -> Iterator[ChatEvent]:
        try:
            for i in range(n):
                if should_stop():
                    return
                time.sleep(delay)
                yield ChatEvent("token", {"text": str(i)})
            yield ChatEvent("done")
        finally:
            if log is not None:
                log.append("closed")

    return make


def test_format_event() -> None:
    assert (
        format_event(ChatEvent("token", {"text": "é"})) == 'event: token\ndata: {"text": "é"}\n\n'
    )


def test_sync_stream_relays_everything() -> None:
    chunks = list(sync_stream(_events(3)))
    assert chunks[0] == PRELUDE
    assert len(chunks) == 1 + 3 + 1


def test_async_stream_relays_everything_in_order() -> None:
    async def collect() -> list[str]:
        return [chunk async for chunk in async_stream(_events(5))]

    chunks = asyncio.run(collect())
    assert chunks[0] == PRELUDE
    assert [c.split('"text": "')[1][0] for c in chunks[1:6]] == list("01234")
    assert chunks[-1].startswith("event: done")


def test_async_stream_stops_producer_when_client_goes_away() -> None:
    log: list[str] = []

    async def read_two_then_disconnect() -> None:
        stream = async_stream(_events(1000, delay=0.01, log=log))
        received = 0
        async for _ in stream:
            received += 1
            if received == 3:
                break
        await stream.aclose()  # what Django does when the client disconnects

    asyncio.run(read_two_then_disconnect())
    deadline = time.time() + 2
    while "closed" not in log and time.time() < deadline:
        time.sleep(0.01)
    assert log == ["closed"], "generator must be closed so Ollama stops generating"
    assert not any(t.name == "chat-stream" and t.is_alive() for t in threading.enumerate())
