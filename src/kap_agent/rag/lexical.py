"""Small BM25 keyword scorer for Turkish text (no dependencies).

Dense embeddings find meaning but blur exact headings such as "kullanım yerleri". Keyword
matching catches those. Words are folded (no diacritics) and cut to 5 letters so that
Turkish suffixes ("yerleri", "yerlerinin") still match.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from kap_agent.ingestion.pages import fold

_WORD = re.compile(r"[a-z0-9]+")
STEM = 5
K1, B = 1.5, 0.75


def tokenize(text: str) -> list[str]:
    return [w[:STEM] for w in _WORD.findall(fold(text)) if len(w) >= 3]


class BM25:
    def __init__(self, docs: list[str]) -> None:
        self._tf = [Counter(tokenize(d)) for d in docs]
        self._len = [sum(tf.values()) for tf in self._tf]
        self._avg = (sum(self._len) / len(docs)) if docs else 0.0
        df: Counter[str] = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        n = len(docs)
        self._idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query: str) -> list[float]:
        terms = [t for t in set(tokenize(query)) if t in self._idf]
        out = []
        for tf, length in zip(self._tf, self._len, strict=True):
            s = 0.0
            for t in terms:
                f = tf.get(t, 0)
                if f:
                    s += self._idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * length / self._avg))
            out.append(s)
        return out
