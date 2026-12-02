"""Build the Tang pilot's data: masked era training sets, the held-out test
set, and the 8-character leak check (pilot-plan.md, ground rules 2-7).

Everything is written under ``data/pilot/k<k>/`` for each masking threshold k:

  eras/<era>/seed<s>.txt          training text, one unmasked segment per line,
                                  characters separated by spaces (KenLM's
                                  character-model input format)
  eras/<era>/seed<s>.lines.tsv    which piece each line came from
  eras/summary.tsv                available and used characters per era
  test.jsonl                      test chunks with their masks
  leak_report.tsv                 leak-check hits (empty file = pass)
"""
from __future__ import annotations

import csv
import json
import random
import tomllib
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import genre as genre_mod
from .catalog import CatalogEntry
from .dating import TextDate, in_era, load_disputed
from .ngram import KgramIndex, kgram_hashes
from .quotes import mask_reuse, mask_text, to_spans, unmasked_segments


def load_config(path: Path) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


# ---------------------------------------------------------------------------
# Corpus access

@dataclass
class Corpus:
    data: Path
    catalog: dict[str, CatalogEntry]
    dates: dict[str, TextDate]

    @property
    def clean_dir(self) -> Path:
        return self.data / "clean"

    def has(self, kr_id: str) -> bool:
        return (self.clean_dir / f"{kr_id}.jsonl").exists()

    def pieces(self, kr_id: str, juan: str | None = None) -> list[dict]:
        from .mandoku import parse_juan_range, read_pieces
        path = self.clean_dir / f"{kr_id}.jsonl"
        if not path.exists():
            return []
        ps = read_pieces(path)
        keep = parse_juan_range(juan)
        if keep is not None:
            ps = [p for p in ps if p["juan"] in keep]
        return ps

    def available(self) -> list[str]:
        return sorted(p.stem for p in self.clean_dir.glob("*.jsonl"))


# ---------------------------------------------------------------------------
# Reference indexes for quotation masking

def index_path(data: Path, k: int, cutoff: int) -> Path:
    return data / "index" / f"k{k}" / f"before_{cutoff}.npy"


def build_reference_indexes(corpus: Corpus, k: int, cutoffs: list[int], log=print) -> None:
    """Cumulative k-gram indexes: before_<c> holds every text with date_hi < c."""
    dated = [(corpus.dates[i].date_hi, i) for i in corpus.available()
             if i in corpus.dates and corpus.dates[i].date_hi is not None]
    dated.sort()
    idx = KgramIndex(k)
    pos = 0
    for c in sorted(cutoffs):
        n_added = 0
        while pos < len(dated) and dated[pos][0] < c:
            for p in corpus.pieces(dated[pos][1]):
                idx.add(p["text"])
            pos += 1
            n_added += 1
        idx.finalize()
        idx.save(index_path(corpus.data, k, c))
        log(f"k={k} before {c}: {pos} texts ({n_added} new), {len(idx):,} distinct {k}-grams")


class IndexCache:
    def __init__(self, data: Path, k: int, cutoffs: list[int]):
        self.data, self.k, self.cutoffs = data, k, sorted(cutoffs)
        self._cache: dict[int, KgramIndex] = {}

    def cutoff_for(self, date_lo: int | None) -> int | None:
        if date_lo is None:
            return None
        ok = [c for c in self.cutoffs if c <= date_lo]
        return ok[-1] if ok else None

    def get(self, date_lo: int | None) -> KgramIndex | None:
        c = self.cutoff_for(date_lo)
        if c is None:
            return None
        if c not in self._cache:
            path = index_path(self.data, self.k, c)
            if not path.exists():
                raise FileNotFoundError(f"{path} missing: run `archaism pilot-index` first")
            self._cache[c] = KgramIndex.load(path, self.k)
        return self._cache[c]


# ---------------------------------------------------------------------------
# Selection helpers

def movement_text_ids(corpus: Corpus, members: list[str]) -> set[str]:
    m = set(members)
    return {kid for kid, e in corpus.catalog.items() if any(p.name in m for p in e.primary_authors)}


def heldouts(era: dict) -> list[str]:
    """An era's held-out sanity texts (``heldout`` may be one id or a list)."""
    h = era.get("heldout") or []
    return [h] if isinstance(h, str) else list(h)


def test_ids(cfg: dict) -> set[str]:
    ids = {t["kr_id"] for t in cfg["test"]["text"]}
    ids |= {h for e in cfg["era"] for h in heldouts(e)}
    return ids


def era_candidates(cfg: dict, era: dict, corpus: Corpus, disputed, log=print) -> list[str]:
    excluded = test_ids(cfg) | set(era.get("exclude", []))
    if era.get("exclude_movement"):
        excluded |= movement_text_ids(corpus, cfg["movement"]["members"])
    out = []
    for kid in corpus.available():
        td = corpus.dates.get(kid)
        if td is None or kid in excluded:
            continue
        if "disputed" in td.flags:
            continue
        if td.tier == "A" or (td.tier == "B" and era.get("allow_tier_b")):
            if in_era(td, era["lo"], era["hi"]):
                out.append(kid)
    for kid in era.get("include", []):
        if kid in excluded:
            log(f"[{era['name']}] include {kid} is a test/excluded text; not used")
            continue
        td = corpus.dates.get(kid)
        if td and "disputed" in td.flags:
            log(f"[{era['name']}] include {kid} is disputed; not used")
            continue
        if not corpus.has(kid):
            log(f"[{era['name']}] include {kid} not fetched/cleaned yet")
            continue
        if kid not in out:
            out.append(kid)
    return sorted(out)


def load_exclusions(data: Path) -> set[str]:
    p = data / "pilot" / "leak_exclusions.tsv"
    if not p.exists():
        return set()
    return {l.split("\t")[0] for l in p.read_text(encoding="utf-8").splitlines()[1:] if l.strip()}


# ---------------------------------------------------------------------------
# Era training sets

@dataclass
class PoolPiece:
    piece_id: str
    kr_id: str
    division: str
    segments: list[str]
    n: int = 0


def test_kgram_index(cfg: dict, corpus: Corpus) -> KgramIndex:
    """Every leak-length k-gram of every test and held-out text (whole texts,
    masked or not), so that training text can be masked against it."""
    idx = KgramIndex(cfg["leak"]["k"])
    for kid in sorted(test_ids(cfg)):
        for p in corpus.pieces(kid):
            idx.add(p["text"])
    return idx.finalize()


def era_pool(cfg: dict, era: dict, corpus: Corpus, cache: IndexCache, k: int,
             exclusions: set[str], test_index: KgramIndex | None = None,
             log=print) -> list[PoolPiece]:
    """Masked training material for one era.

    Besides quotation masking, any stretch of training text that shares an
    8-character string with a test or held-out text is masked too (when
    ``leak.mask_in_training`` is on), so the leak check passes by
    construction: what is removed is exactly the overlap, mostly official
    titles and formulae (同中書門下平章事, 上柱國賜紫金魚袋), and real reuse.
    """
    disputed = None
    pool: list[PoolPiece] = []
    for kid in era_candidates(cfg, era, corpus, disputed, log):
        td = corpus.dates.get(kid)
        date_lo = td.date_lo if td and td.date_lo is not None else era["lo"]
        index = cache.get(date_lo)
        for p in corpus.pieces(kid):
            if p["piece_id"] in exclusions:
                continue
            m = mask_text(p["text"], index, k, cfg["masking"].get("formulas", True))
            if test_index is not None:
                m |= mask_reuse(p["text"], test_index)
            segs = unmasked_segments(p["text"], m, min_len=2)
            n = sum(len(s) for s in segs)
            if n:
                pool.append(PoolPiece(p["piece_id"], kid, kid[:3], segs, n))
    return pool


def subsample(pool: list[PoolPiece], budget: int, max_share: float, seed: int) -> list[tuple[PoolPiece, int]]:
    """Random pieces until the budget is reached, capping each division's share.

    Returns (piece, n_segments_used) pairs; the last piece may be cut short so
    the total is exactly the budget when enough material exists.
    """
    rng = random.Random(seed)
    order = pool[:]
    rng.shuffle(order)
    cap = int(budget * max_share) if max_share < 1 else budget
    used_div: dict[str, int] = defaultdict(int)
    total = 0
    chosen = []
    for pp in order:
        if total >= budget:
            break
        room = min(budget - total, cap - used_div[pp.division])
        if room <= 0:
            continue
        take, n_seg = 0, 0
        for s in pp.segments:
            if take + len(s) > room:
                break
            take += len(s)
            n_seg += 1
        if n_seg == 0:
            continue
        chosen.append((pp, n_seg))
        used_div[pp.division] += take
        total += take
    return chosen


def achievable(by_div: dict[str, int], share: float) -> int:
    """Largest budget B an era can fill when no division may supply more than
    ``share`` of B: the largest B with sum_d min(avail_d, share * B) >= B."""
    total = sum(by_div.values())
    if share >= 1:
        return total
    lo, hi = 0, total
    while lo < hi:
        mid = (lo + hi + 1) // 2
        # f(B) = sum_d min(a_d, share * B) - B is concave with f(0) = 0, so
        # the feasible budgets form an interval and bisection is exact
        if sum(min(a, mid * share) for a in by_div.values()) >= mid:
            lo = mid
        else:
            hi = mid - 1
    return lo


VARIANTS = ("main", "full", "no_liu")


def apply_variant(cfg: dict, variant: str) -> dict:
    """Robustness variants decided by Simon on 2 December 2026.

    main:   equal training size for every era, three seeds (the main result).
    full:   every era trains on all the text it can supply under the division
            cap (sizes unequal), one seed.
    no_liu: as main, but the Mid-Tang model is trained without 劉禹錫's
            collection (KR4c0051), who was close to 韓愈 and 柳宗元.
    """
    import copy
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; choose from {VARIANTS}")
    cfg = copy.deepcopy(cfg)
    if variant == "full":
        cfg["budget"]["equal"] = False
        cfg["budget"]["seeds"] = cfg["budget"]["seeds"][:1]
    if variant == "no_liu":
        for era in cfg["era"]:
            if era["name"] == "mid_tang":
                era["include"] = [x for x in era.get("include", []) if x != "KR4c0051"]
                era["exclude"] = list(era.get("exclude", [])) + ["KR4c0051"]
    return cfg


def eras_dir(data: Path, k: int, variant: str = "main") -> Path:
    return data / "pilot" / f"k{k}" / ("eras" if variant == "main" else f"eras_{variant}")


def build_eras(cfg: dict, corpus: Corpus, k: int, variant: str = "main", log=print) -> dict[str, dict]:
    cfg = apply_variant(cfg, variant)
    cache = IndexCache(corpus.data, k, cfg["masking"]["cutoffs"])
    exclusions = load_exclusions(corpus.data)
    test_index = test_kgram_index(cfg, corpus) if cfg["leak"].get("mask_in_training", True) else None
    share = cfg["budget"].get("max_share_per_division", 1.0)
    pools = {}
    for era in cfg["era"]:
        pools[era["name"]] = era_pool(cfg, era, corpus, cache, k, exclusions, test_index, log)
    avail = {name: sum(p.n for p in pool) for name, pool in pools.items()}
    # What each era can actually supply under the division cap. Using raw
    # availability here let Mid-Tang fall short of the shared budget (its 史部
    # texts exceed half of it), so the eras were not equal in size.
    reach = {}
    for name, pool in pools.items():
        by_div: dict[str, int] = defaultdict(int)
        for p_ in pool:
            by_div[p_.division] += p_.n
        reach[name] = achievable(by_div, share)
    budgets = {name: reach[name] for name in pools}
    if cfg["budget"].get("equal", True):
        b = cfg["budget"].get("chars_per_era") or min(reach.values() or [0])
        budgets = {name: b for name in pools}
        budget = b
        if budget < cfg["budget"].get("min_chars_per_era", 0):
            log(f"WARNING k={k}: training budget {budget:,} is below the minimum "
                f"{cfg['budget']['min_chars_per_era']:,}; smallest era decides it: {reach}")
    out_dir = eras_dir(corpus.data, k, variant)
    # drop training sets of eras no longer in the configuration (e.g. the
    # Warring States and Western Han sets from before the 2 December merge)
    import shutil
    names = {e["name"] for e in cfg["era"]}
    if out_dir.exists():
        for d in out_dir.iterdir():
            if d.is_dir() and d.name not in names:
                shutil.rmtree(d)
    summary = {}
    for era in cfg["era"]:
        name = era["name"]
        pool = pools[name]
        by_div: dict[str, int] = defaultdict(int)
        for p in pool:
            by_div[p.division] += p.n
        used_per_seed = []
        budget = budgets[name]
        for seed in cfg["budget"]["seeds"]:
            chosen = subsample(pool, budget, share, seed)
            d = out_dir / name
            d.mkdir(parents=True, exist_ok=True)
            n_used = 0
            with (d / f"seed{seed}.txt").open("w", encoding="utf-8") as ft, \
                 (d / f"seed{seed}.lines.tsv").open("w", encoding="utf-8") as fl:
                fl.write("line\tpiece_id\n")
                line = 0
                for pp, n_seg in chosen:
                    for s in pp.segments[:n_seg]:
                        ft.write(" ".join(s) + "\n")
                        line += 1
                        fl.write(f"{line}\t{pp.piece_id}\n")
                        n_used += len(s)
            used_per_seed.append(n_used)
        summary[name] = {"available": avail[name], "budget": budget, "used": used_per_seed,
                         "texts": len({p.kr_id for p in pool}), "pieces": len(pool),
                         "by_division": dict(by_div)}
        log(f"k={k} {name}: {len({p.kr_id for p in pool})} texts, {avail[name]:,} chars available, "
            f"used {used_per_seed} (budget {budget:,}); by division {dict(by_div)}")
    with (out_dir / "summary.tsv").open("w", encoding="utf-8") as fh:
        fh.write("era\ttexts\tpieces\tavailable\tbudget\tused_per_seed\tby_division\n")
        for name, s in summary.items():
            fh.write(f"{name}\t{s['texts']}\t{s['pieces']}\t{s['available']}\t{s['budget']}\t"
                     f"{','.join(map(str, s['used']))}\t{json.dumps(s['by_division'])}\n")
    return summary


# ---------------------------------------------------------------------------
# Test set

def chunk_spans(mask: np.ndarray, size: int, min_last: int) -> list[tuple[int, int]]:
    """Cut a piece into spans holding `size` unmasked characters each.

    A final span with fewer than `min_last` unmasked characters is merged into
    the previous one (counting rule 5, proposed). A piece too short for one
    full chunk is a single span.
    """
    n = len(mask)
    unm = np.cumsum(~mask)
    spans, start, target = [], 0, size
    for i in range(n):
        if unm[i] >= target:
            spans.append((start, i + 1))
            start, target = i + 1, target + size
    if start < n:
        rest = int(unm[-1] - (unm[start - 1] if start else 0))
        if spans and rest < min_last:
            spans[-1] = (spans[-1][0], n)
        else:
            spans.append((start, n))
    return spans


def build_test(cfg: dict, corpus: Corpus, k: int, log=print) -> Path:
    cache = IndexCache(corpus.data, k, cfg["masking"]["cutoffs"])
    tc = cfg["test"]
    shared = set(tc["genres"])
    items = [dict(t, role="target") for t in tc["text"]]
    for era in cfg["era"]:
        for h in heldouts(era):
            items.append({"kr_id": h, "author": "", "group": f"sanity:{era['name']}",
                          "role": "sanity", "era": era["name"]})
    out = corpus.data / "pilot" / f"k{k}" / "test.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    n_chunks = 0
    with out.open("w", encoding="utf-8") as fh:
        for t in items:
            kid = t["kr_id"]
            if not corpus.has(kid):
                log(f"test text {kid} not fetched/cleaned yet; skipped")
                continue
            td = corpus.dates.get(kid)
            index = cache.get(td.date_lo if td else None)
            if index is None:
                log(f"test text {kid}: no date, so no reuse masking (formulas only)")
            for p in corpus.pieces(kid, t.get("juan")):
                fine, group, source = genre_mod.tag(p["title"], p["section"])
                m = mask_text(p["text"], index, k, cfg["masking"].get("formulas", True))
                spans = chunk_spans(m, tc["chunk_chars"], tc["min_last_chunk"])
                for ci, (a, b) in enumerate(spans, 1):
                    sub = m[a:b]
                    rec = {
                        "piece_id": p["piece_id"], "chunk": ci, "n_chunks": len(spans),
                        "kr_id": kid, "author": t.get("author", ""), "group": t["group"],
                        "role": t["role"], "title": p["title"], "section": p["section"],
                        "genre": fine, "genre_group": group, "genre_source": source,
                        "shared_genre": group in shared, "juan": p["juan"],
                        "date_lo": td.date_lo if td else None, "date_hi": td.date_hi if td else None,
                        "text": p["text"][a:b], "masked": to_spans(sub),
                        "n_unmasked": int((~sub).sum()), "short": int((~sub).sum()) < tc["chunk_chars"],
                    }
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    n_chunks += 1
    log(f"k={k}: {n_chunks} test chunks -> {out}")
    return out


# ---------------------------------------------------------------------------
# Leak check

def leak_check(cfg: dict, data: Path, k_mask: int, write_exclusions: bool = False, log=print) -> int:
    """Pilot rule 3: no 8-character string of an (unmasked) test passage may
    occur in (unmasked) training data. Returns the number of hits."""
    lk = cfg["leak"]["k"]
    base = data / "pilot" / f"k{k_mask}"
    # every variant's training sets (eras, eras_full, eras_no_liu)
    train_files = sorted(base.glob("eras*/*/seed*.txt"))
    if not train_files:
        raise FileNotFoundError(f"no training files under {base / 'eras'}: run pilot-build first")
    idx = KgramIndex(lk)
    for f in train_files:
        with f.open(encoding="utf-8") as fh:
            for line in fh:
                idx.add(line.strip().replace(" ", ""))
    idx.finalize()
    hits: list[dict] = []
    wanted: dict[int, list[dict]] = defaultdict(list)
    with (base / "test.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            text = rec["text"]
            mask = np.zeros(len(text), dtype=bool)
            for a, b in rec["masked"]:
                mask[a:b] = True
            pos = 0
            for seg in unmasked_segments(text, mask, min_len=lk):
                start = text.index(seg, pos)
                pos = start + len(seg)
                h = kgram_hashes(seg, lk)
                for i in np.flatnonzero(idx.contains(h)):
                    hit = {"piece_id": rec["piece_id"], "chunk": rec["chunk"],
                           "offset": start + int(i), "string": seg[i:i + lk]}
                    hits.append(hit)
                    wanted[int(h[i])].append(hit)
    # verify each hit as a real string and find where it occurs in training
    sources: dict[str, set[str]] = defaultdict(set)
    if wanted:
        keys = np.array(sorted(wanted), dtype=np.uint64)
        for f in train_files:
            era, seed = f.parent.name, f.stem
            lines_tsv = f.with_name(f"{f.stem}.lines.tsv")
            pid_of = {}
            with lines_tsv.open(encoding="utf-8") as fl:
                next(fl)
                for row in fl:
                    ln, pid = row.rstrip("\n").split("\t")
                    pid_of[int(ln)] = pid
            with f.open(encoding="utf-8") as fh:
                for ln, line in enumerate(fh, 1):
                    s = line.strip().replace(" ", "")
                    h = kgram_hashes(s, lk)
                    if len(h) == 0:
                        continue
                    pos = np.searchsorted(keys, h)
                    pos = np.minimum(pos, len(keys) - 1)
                    for i in np.flatnonzero(keys[pos] == h):
                        string = s[i:i + lk]
                        for hit in wanted[int(h[i])]:
                            if hit["string"] == string:
                                sources[hit["string"]].add(f"{era}/{seed}:{pid_of.get(ln, '?')}")
    verified = [h for h in hits if sources.get(h["string"])]
    out = base / "leak_report.tsv"
    with out.open("w", encoding="utf-8") as fh:
        fh.write("piece_id\tchunk\toffset\tstring\tfound_in\n")
        for h in verified:
            fh.write(f"{h['piece_id']}\t{h['chunk']}\t{h['offset']}\t{h['string']}\t"
                     f"{';'.join(sorted(sources[h['string']])[:5])}\n")
    log(f"k={k_mask}: leak check, {len(verified)} verified hits "
        f"({len(hits) - len(verified)} hash-only hits discarded) -> {out}")
    if write_exclusions and verified:
        ex = data / "pilot" / "leak_exclusions.tsv"
        existing = load_exclusions(data)
        new = {src.split(":", 1)[1] for h in verified for src in sources[h["string"]]}
        rows = sorted(existing | new)
        ex.write_text("piece_id\n" + "".join(f"{r}\n" for r in rows), encoding="utf-8")
        log(f"wrote {len(rows)} training pieces to {ex}; rebuild with `archaism pilot-build`")
    return len(verified)
