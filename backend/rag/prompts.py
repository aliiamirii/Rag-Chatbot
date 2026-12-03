"""Prompt text and message assembly."""

from collections.abc import Sequence
from typing import TypedDict

from rag.retrieval import RetrievedChunk

NOT_FOUND_MESSAGE = "I couldn't find this in your documents."

SYSTEM_PROMPT = """You are a careful assistant that answers questions using ONLY the \
context excerpts provided from the user's documents.

Rules:
- Use only facts stated in the context. Do not use outside knowledge, even if you know the answer.
- If the context does not contain the answer, reply exactly: "I don't know based on your \
documents." Do not guess.
- Be concise and direct. Use short paragraphs or bullet points when helpful.
- When you use an excerpt, cite it by its number in square brackets, like [1] or [2].
- Earlier conversation turns are only there to understand follow-up questions; \
facts must still come from the context."""


class Message(TypedDict):
    role: str
    content: str


def _source_label(chunk: RetrievedChunk) -> str:
    return f"{chunk.filename}, page {chunk.page}" if chunk.page else chunk.filename


def build_context(chunks: Sequence[RetrievedChunk]) -> str:
    return "\n\n".join(
        f"[{n}] ({_source_label(chunk)})\n{chunk.text}" for n, chunk in enumerate(chunks, start=1)
    )


def build_messages(
    question: str, history: Sequence[Message], chunks: Sequence[RetrievedChunk]
) -> list[Message]:
    user_turn = (
        f"Context from the user's documents:\n\n{build_context(chunks)}\n\n---\n\n"
        f"Question: {question}"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": user_turn},
    ]
