"""Character k-gram hashing with numpy, for quotation masking and leak checks.

A k-gram is a run of k consecutive characters. Each one is turned into a
64-bit number (a hash), so "has this 8-character string appeared before?"
becomes "is this number in a sorted array?", which numpy answers quickly for
hundreds of millions of k-grams. Two different strings getting the same
64-bit hash is possible in principle but, at these corpus sizes, the chance
is about one in ten billion per lookup; reported leak hits are re-checked as
real strings anyway.

Memory: an index holds 8 bytes per distinct k-gram, so a 200-million-character
reference corpus needs about 1.6 GB per k. Build one k at a time.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np

P = np.uint64(0x100000001B3)  # FNV prime; any large odd number works


def encode(text: str) -> np.ndarray:
    return np.frombuffer(text.encode("utf-32-le"), dtype=np.uint32).astype(np.uint64)


def kgram_hashes(text: str | np.ndarray, k: int) -> np.ndarray:
    """Hash of every k-gram; element i is the hash of text[i:i+k]."""
    arr = encode(text) if isinstance(text, str) else text
    n = len(arr) - k + 1
    if n <= 0:
        return np.zeros(0, dtype=np.uint64)
    h = np.zeros(n, dtype=np.uint64)
    with np.errstate(over="ignore"):
        for j in range(k):
            h = h * P + arr[j:j + n] + np.uint64(1)
    return h


def segments_hashes(segments: Iterable[str], k: int) -> np.ndarray:
    """Unique k-gram hashes over several strings; no k-gram spans two segments."""
    parts = [np.unique(kgram_hashes(s, k)) for s in segments if len(s) >= k]
    if not parts:
        return np.zeros(0, dtype=np.uint64)
    return np.unique(np.concatenate(parts))


class KgramIndex:
    """A sorted array of unique k-gram hashes, built incrementally."""

    def __init__(self, k: int, flush_every: int = 50_000_000):
        self.k = k
        self._chunks: list[np.ndarray] = []
        self._pending = 0
        self._flush_every = flush_every
        self.arr = np.zeros(0, dtype=np.uint64)

    def add(self, text: str) -> None:
        if len(text) < self.k:
            return
        h = np.unique(kgram_hashes(text, self.k))
        self._chunks.append(h)
        self._pending += len(h)
        if self._pending >= self._flush_every:
            self._flush()

    def _flush(self) -> None:
        if self._chunks:
            self.arr = np.unique(np.concatenate([self.arr, *self._chunks]))
            self._chunks, self._pending = [], 0

    def finalize(self) -> "KgramIndex":
        self._flush()
        return self

    def __len__(self) -> int:
        self._flush()
        return len(self.arr)

    def contains(self, hashes: np.ndarray) -> np.ndarray:
        self._flush()
        if len(self.arr) == 0 or len(hashes) == 0:
            return np.zeros(len(hashes), dtype=bool)
        pos = np.searchsorted(self.arr, hashes)
        pos = np.minimum(pos, len(self.arr) - 1)
        return self.arr[pos] == hashes

    def save(self, path: Path) -> None:
        self._flush()
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, self.arr)

    @classmethod
    def load(cls, path: Path, k: int) -> "KgramIndex":
        idx = cls(k)
        idx.arr = np.load(path)
        return idx


def cover(starts: np.ndarray, k: int, n: int) -> np.ndarray:
    """Boolean mask of length n covering [s, s+k) for every start s."""
    d = np.zeros(n + 1, dtype=np.int32)
    np.add.at(d, starts, 1)
    np.add.at(d, np.minimum(starts + k, n), -1)
    return np.cumsum(d[:n]) > 0
