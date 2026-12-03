import hashlib
from collections.abc import Sequence


def fake_embed(texts: Sequence[str]) -> list[list[float]]:
    """Deterministic bag-of-words embedding so tests never need Ollama."""
    vectors = []
    for text in texts:
        vector = [0.0] * 64
        for word in text.lower().split():
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
        vector[0] += 0.01  # never all-zero
        vectors.append(vector)
    return vectors
