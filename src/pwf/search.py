"""
Permission-aware hybrid search over one firm's clauses or matters: BM25 and a hashed character n-gram dense score,
fused by reciprocal rank, with the permission mask and metadata filters applied before ranking, so nothing the asker
may not read is ever ranked, counted or returned.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from functools import lru_cache

import numpy as np

TOKEN = re.compile(r"\w+", re.UNICODE)
DIM = 1024


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


@lru_cache(maxsize=300_000)
def _slot(gram: str) -> tuple[int, float]:
    h = int.from_bytes(hashlib.blake2b(gram.encode(), digest_size=4).digest(), "little")
    return h % DIM, (1.0 if h & 1 << 31 else -1.0)


def embed(texts: list[str]) -> np.ndarray:
    """Character trigrams of each word: tolerant of inflection, typos and compound words."""
    out = np.zeros((len(texts), DIM), dtype=np.float32)
    for i, t in enumerate(texts):
        for w in tokens(t):
            s = f"<{w}>"
            for j in range(len(s) - 2):
                c, sign = _slot(s[j : j + 3])
                out[i, c] += sign
    n = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.maximum(n, 1e-9)


class Index:
    def __init__(self, texts: list[str], k1: float = 1.2, b: float = 0.75) -> None:
        self.n = len(texts)
        docs = [tokens(t) for t in texts]
        self.vocab: dict[str, int] = {}
        for d in docs:
            for w in d:
                self.vocab.setdefault(w, len(self.vocab))
        tf = np.zeros((len(self.vocab), self.n), dtype=np.float32)
        for j, d in enumerate(docs):
            for w, c in Counter(d).items():
                tf[self.vocab[w], j] = c
        dl = np.array([len(d) for d in docs], dtype=np.float32)
        df = (tf > 0).sum(axis=1)
        self.idf = np.log(1 + (self.n - df + 0.5) / (df + 0.5)).astype(np.float32)
        norm = k1 * (1 - b + b * dl / max(dl.mean(), 1e-9))
        self.weights = (tf * (k1 + 1) / (tf + norm[None, :])) * self.idf[:, None]
        self.dense = embed(texts)

    def bm25(self, query: str) -> np.ndarray:
        rows = [self.vocab[w] for w in tokens(query) if w in self.vocab]
        return self.weights[rows].sum(axis=0) if rows else np.zeros(self.n, dtype=np.float32)

    def search(
        self, query: str, allowed: np.ndarray, k: int, hybrid: bool = True, rrf_k: int = 60, candidates: int = 50, boost: np.ndarray | None = None
    ) -> np.ndarray:
        """Top-k indices among `allowed` (a boolean mask applied before ranking)."""
        idx = np.flatnonzero(allowed)
        if len(idx) == 0:
            return idx
        s = self.bm25(query)[idx]
        score = np.zeros(len(idx))
        order = np.argsort(-s, kind="stable")[:candidates]
        score[order] += 1.0 / (rrf_k + np.arange(1, len(order) + 1))
        if hybrid:
            d = self.dense[idx] @ embed([query])[0]
            od = np.argsort(-d, kind="stable")[:candidates]
            score[od] += 1.0 / (rrf_k + np.arange(1, len(od) + 1))
        if boost is not None:
            score += np.where(score > 0, boost[idx], 0.0)
        top = np.argsort(-score, kind="stable")[:k]
        return idx[top[score[top] > 0]]
