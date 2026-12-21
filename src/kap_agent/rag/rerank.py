"""Cross-encoder reranking: read query and passage TOGETHER and score how well they match.

Embeddings compare two separately computed vectors (fast, approximate). A cross-encoder is
slower but much more precise, so it is applied only to a short candidate list.
"""

from __future__ import annotations

from typing import Protocol

MMARCO = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # small, multilingual
BGE_M3 = "BAAI/bge-reranker-v2-m3"  # larger, strong multilingual


class Reranker(Protocol):
    def score(self, query: str, passages: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    def __init__(self, model_name: str = MMARCO, batch_size: int = 8, max_length: int = 384):
        self._name, self._batch, self._max = model_name, batch_size, max_length
        self._model = None

    def score(self, query: str, passages: list[str]) -> list[float]:
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self._name, max_length=self._max, device="cpu")
        pairs = [(query, p) for p in passages]
        return [float(s) for s in self._model.predict(pairs, batch_size=self._batch)]
