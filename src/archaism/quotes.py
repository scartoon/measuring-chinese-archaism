"""Quotation masking (pilot ground rule 6; counting rule 3).

Two passes, both on normalised text (Han characters only, no punctuation):

1. Verbatim reuse. Every run of k characters that also occurs anywhere in an
   earlier-dated text is masked, together with the whole matching run. With
   k = 8, any stretch of eight or more characters copied from an older book
   disappears. Results are reported at k = 12, 8 and 6: smaller k masks more
   (including some ordinary stock phrases), so if an archaism gap survives at
   k = 6 it is not quotation.

2. Explicit quotation formulas. A short quotation (shorter than k) slips past
   pass 1, so after a formula such as 詩曰, 書云, 傳曰, 孔子曰, 語曰 the next
   k - 1 characters are masked as well, together with the formula itself.
   Only book names count (see SOURCES). The window grows with k, so a text
   with no earlier texts to match against (the 論語) loses slightly more at
   k = 12 than at k = 6.
   Kanripo texts are mostly unpunctuated, so the end of the quotation is not
   visible; k - 1 characters is the longest stretch pass 1 could have missed.

Masked characters are not deleted. They are excluded from scores and from
training counts, but stay in place so their neighbours keep their context.
When training an n-gram model, the unmasked stretches are used as separate
segments, so no n-gram spans a mask.
"""
from __future__ import annotations

import re

import numpy as np

from .ngram import KgramIndex, cover, kgram_hashes

# Books commonly named in quotation formulas. People (孔子曰, 子曰, 孟子曰 ...)
# are deliberately left out: in pre-Han texts those formulas introduce
# reported speech, not quotation of an earlier book, and masking them would
# remove a quarter of the 論語. Quotations of people that run to k
# characters or more are still caught by pass 1.
SOURCES = [
    "詩", "書", "易", "禮", "傳", "記", "語", "諺", "春秋", "經", "周書", "商書", "夏書", "虞書",
    "大雅", "小雅", "國風", "頌", "周易", "禮記", "論語", "左氏", "左傳", "穀梁", "公羊",
    "太誓", "泰誓", "洪範", "月令", "爾雅", "周禮", "孝經",
]
FORMULA_RE = re.compile("(?:" + "|".join(sorted(set(SOURCES), key=len, reverse=True)) + ")(?:曰|云)")


def mask_reuse(text: str, index: KgramIndex) -> np.ndarray:
    """Pass 1: mask every k-gram found in the reference index."""
    n = len(text)
    if n < index.k:
        return np.zeros(n, dtype=bool)
    hits = index.contains(kgram_hashes(text, index.k))
    return cover(np.flatnonzero(hits), index.k, n)


def mask_formulas(text: str, k: int) -> np.ndarray:
    """Pass 2: mask formula + the next k-1 characters."""
    n = len(text)
    m = np.zeros(n, dtype=bool)
    for mt in FORMULA_RE.finditer(text):
        m[mt.start(): min(n, mt.end() + k - 1)] = True
    return m


def mask_text(text: str, index: KgramIndex | None, k: int, formulas: bool = True) -> np.ndarray:
    m = np.zeros(len(text), dtype=bool)
    if index is not None:
        m |= mask_reuse(text, index)
    if formulas:
        m |= mask_formulas(text, k)
    return m


def to_spans(mask: np.ndarray) -> list[list[int]]:
    """Boolean mask -> [[start, end), ...]."""
    if not mask.any():
        return []
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return [[int(s), int(e)] for s, e in zip(starts, ends)]


def from_spans(spans: list[list[int]], n: int) -> np.ndarray:
    m = np.zeros(n, dtype=bool)
    for s, e in spans:
        m[s:e] = True
    return m


def unmasked_segments(text: str, mask: np.ndarray, min_len: int = 1) -> list[str]:
    segs, start = [], None
    for i, flag in enumerate(mask.tolist() + [True]):
        if not flag and start is None:
            start = i
        elif flag and start is not None:
            if i - start >= min_len:
                segs.append(text[start:i])
            start = None
    return segs
