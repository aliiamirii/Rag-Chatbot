"""Shared Ollama client and model-availability helpers."""

from dataclasses import dataclass
from functools import lru_cache

import ollama
from django.conf import settings


@lru_cache(maxsize=1)
def get_client() -> ollama.Client:
    """Client for chat: generous timeout, since a CPU may need a while to load the model."""
    return ollama.Client(host=settings.OLLAMA_HOST, timeout=settings.CHAT_TIMEOUT)


@lru_cache(maxsize=1)
def get_embed_client() -> ollama.Client:
    """Client for embeddings: bounded, so a stalled Ollama fails ingestion instead of hanging."""
    return ollama.Client(host=settings.OLLAMA_HOST, timeout=settings.EMBED_TIMEOUT)


def normalize_model_name(name: str) -> str:
    """Ollama lists `all-minilm` as `all-minilm:latest`."""
    return name if ":" in name else f"{name}:latest"


@dataclass(frozen=True)
class HealthReport:
    ollama_reachable: bool
    embed_model: str
    embed_model_installed: bool
    chat_model: str
    chat_model_installed: bool
    detail: str

    @property
    def ok(self) -> bool:
        return self.ollama_reachable and self.embed_model_installed and self.chat_model_installed


def check_health() -> HealthReport:
    embed_model = settings.EMBED_MODEL
    chat_model = settings.CHAT_MODEL
    try:
        client = ollama.Client(host=settings.OLLAMA_HOST, timeout=5)  # status must answer fast
        installed = {normalize_model_name(m.model or "") for m in client.list().models}
    except Exception as exc:  # noqa: BLE001 - any failure means "unreachable"
        return HealthReport(
            ollama_reachable=False,
            embed_model=embed_model,
            embed_model_installed=False,
            chat_model=chat_model,
            chat_model_installed=False,
            detail=(
                f"Cannot reach Ollama at {settings.OLLAMA_HOST}. "
                f"Start it with `ollama serve`. ({exc.__class__.__name__})"
            ),
        )

    embed_ok = normalize_model_name(embed_model) in installed
    chat_ok = normalize_model_name(chat_model) in installed
    missing = [
        f"`ollama pull {m}`" for m, ok in ((embed_model, embed_ok), (chat_model, chat_ok)) if not ok
    ]
    detail = (
        "Ollama is ready." if not missing else "Missing models. Run " + " and ".join(missing) + "."
    )
    return HealthReport(
        ollama_reachable=True,
        embed_model=embed_model,
        embed_model_installed=embed_ok,
        chat_model=chat_model,
        chat_model_installed=chat_ok,
        detail=detail,
    )
