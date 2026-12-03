import json
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from django.core.files import File
from rest_framework.test import APIClient

from documents.services import create_documents
from rag.prompts import NOT_FOUND_MESSAGE

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("isolated_rag")]


class FakeOllama:
    def __init__(self, tokens: list[str], fail: Exception | None = None) -> None:
        self.tokens = tokens
        self.fail = fail
        self.calls: list[dict[str, Any]] = []

    def chat(self, **kwargs: Any) -> Iterator[SimpleNamespace]:
        self.calls.append(kwargs)
        if self.fail:
            raise self.fail
        return (SimpleNamespace(message=SimpleNamespace(content=t)) for t in self.tokens)


def parse_sse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = [line for line in block.split("\n") if not line.startswith(":")]
        if not lines:
            continue
        kind = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        events.append((kind, data))
    return events


def _post(client: APIClient, payload: dict[str, Any]) -> tuple[int, list[tuple[str, Any]]]:
    # Browsers send this Accept header; it must not trigger a 406.
    response = client.post("/api/chat/", payload, format="json", HTTP_ACCEPT="text/event-stream")
    if response.status_code != 200:
        return response.status_code, [("json", response.json())]
    assert response["Content-Type"].startswith("text/event-stream")
    body = b"".join(response.streaming_content).decode()
    return 200, parse_sse(body)


@pytest.fixture
def with_docs(isolated_rag: None, fixtures_dir: Path) -> None:
    with (fixtures_dir / "sample.md").open("rb") as handle:
        create_documents([File(handle, name="sample.md")])


@pytest.fixture
def fake_llm(monkeypatch: pytest.MonkeyPatch) -> FakeOllama:
    fake = FakeOllama(["Tomatoes need ", "6 to 8 hours", " [1]."])
    monkeypatch.setattr("rag.chat.get_client", lambda: fake)
    return fake


@pytest.mark.usefixtures("with_docs")
def test_answer_streams_tokens_then_sources_then_done(fake_llm: FakeOllama, settings: Any) -> None:
    settings.MAX_DISTANCE = 0.9
    status, events = _post(APIClient(), {"message": "How much sunlight do tomatoes need?"})
    assert status == 200
    kinds = [kind for kind, _ in events]
    assert kinds == ["token", "token", "token", "sources", "done"]
    assert (
        "".join(d["text"] for k, d in events if k == "token") == "Tomatoes need 6 to 8 hours [1]."
    )
    (source,) = events[3][1]["sources"]
    assert source["filename"] == "sample.md"
    assert source["page"] is None
    assert "Tomatoes" in source["snippet"]
    assert fake_llm.calls[0]["options"]["temperature"] == settings.CHAT_TEMPERATURE


@pytest.mark.usefixtures("with_docs")
def test_history_is_trimmed_and_passed(fake_llm: FakeOllama, settings: Any) -> None:
    settings.MAX_DISTANCE = 0.9
    settings.CHAT_HISTORY_MESSAGES = 2
    history = [{"role": "user", "content": f"q{i}"} for i in range(5)]
    _post(APIClient(), {"message": "tomatoes sunlight", "history": history})
    messages = fake_llm.calls[0]["messages"]
    assert [m["content"] for m in messages[1:-1]] == ["q3", "q4"]
    assert messages[0]["role"] == "system"
    assert "Question: tomatoes sunlight" in messages[-1]["content"]


@pytest.mark.usefixtures("with_docs")
def test_unrelated_question_skips_llm(fake_llm: FakeOllama, settings: Any) -> None:
    settings.MAX_DISTANCE = 0.05
    _, events = _post(APIClient(), {"message": "quantum chromodynamics"})
    assert events == [
        ("token", {"text": NOT_FOUND_MESSAGE}),
        ("sources", {"sources": []}),
        ("done", {}),
    ]
    assert fake_llm.calls == []


def test_empty_library_returns_not_found(fake_llm: FakeOllama) -> None:
    _, events = _post(APIClient(), {"message": "anything"})
    assert events[0] == ("token", {"text": NOT_FOUND_MESSAGE})


@pytest.mark.usefixtures("with_docs")
def test_llm_failure_becomes_error_event(monkeypatch: pytest.MonkeyPatch, settings: Any) -> None:
    import ollama

    settings.MAX_DISTANCE = 0.9
    fake = FakeOllama([], fail=ollama.ResponseError("model not found", 404))
    monkeypatch.setattr("rag.chat.get_client", lambda: fake)
    _, events = _post(APIClient(), {"message": "tomatoes"})
    assert events[-1][0] == "error"
    assert "ollama pull" in events[-1][1]["detail"]


@pytest.mark.parametrize(
    "payload",
    [{}, {"message": ""}, {"message": "hi", "history": [{"role": "system", "content": "x"}]}],
)
def test_invalid_requests_are_rejected(payload: dict[str, Any]) -> None:
    status, events = _post(APIClient(), payload)
    assert status == 400
    assert "detail" in events[0][1]
