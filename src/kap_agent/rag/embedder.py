"""Local multilingual embeddings (no network after the first model download).

multilingual-e5 expects a role prefix: "passage: " for stored text and "query: " for
questions. Without the prefixes retrieval quality drops noticeably.
"""

from __future__ import annotations

from typing import Protocol

MODEL_NAME = "intfloat/multilingual-e5-small"


class Embedder(Protocol):
    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class E5Embedder:
    """Loads the model on first use: importing this module stays cheap."""

    def __init__(self, model_name: str = MODEL_NAME, batch_size: int = 16) -> None:
        self._name = model_name
        self._batch = batch_size
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._name, device="cpu")
            self._model.max_seq_length = 320  # 800 Turkish characters are roughly 250-300 tokens
        return self._model

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        vectors = self._load().encode(
            [f"passage: {t}" for t in texts],
            batch_size=self._batch,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        vector = self._load().encode([f"query: {text}"], normalize_embeddings=True)
        return vector[0].tolist()
