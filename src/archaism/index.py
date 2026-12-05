"""The archaism index: a continuous replacement for the collapsing era date.

Rules fixed on 5 December 2026, before the index was computed on any data,
and committed before this module was first run (docs/archaism-index.md has
the plain-language explanation and the reasons; pilot-plan.md points there).

The 2 December linguistic date weights each era by 2^(-summed surprisal).
Over a 300-character chunk the Mid-Tang and classical models differ by
hundreds of bits, so the weights are all-or-nothing and the piece medians
collapse to 800. The index never exponentiates: it works with the
difference in average surprisal directly.

1. Lean of a chunk: bits per character under the Mid-Tang model minus bits
   per character under the classical model (seeds averaged, unmasked
   characters only). Positive means the classical model is less surprised.
   This is the quantity the blind-test decision rule already uses.
2. Lean of a piece (or of a held-out text): its chunks' leans averaged with
   each chunk weighted by its unmasked characters, i.e. total bits
   difference divided by total characters.
3. Ruler. T = lean of the held-out Mid-Tang text(s) (大唐新語); C = the
   average of the leans of the held-out classical texts (孟子 正文, 鹽鐵論),
   each text counted once. D = C - T. Held-out texts are taken from the
   ``heldout`` entries of the first (classical) and last (Mid-Tang) era in
   config/pilot.toml. Each k and variant gets its own ruler from its own
   models.
4. Archaism index of a piece: AI = (lean - T) / D. 0 reads like the
   held-out Tang text, 1 like the held-out classical texts. Values below 0
   or above 1 are allowed.
5. Reference and gap: exactly as on 2 December, with AI in place of the
   date and the sign turned round so that positive means older. Shared
   genres only; the reference for a genre is the median AI of 陸贄 and
   權德輿 pieces in it; a piece's gap is its AI minus that reference; an
   author's gap is the median of his piece gaps. Bootstrap: 1,000 resamples
   of pieces within each author, references recomputed, seed 20261202,
   middle 95%. The ruler is held fixed in the bootstrap (it is a unit of
   measurement; criterion 1' checks it separately).

Criteria (main: full channel, k = 8, main models):

1'. Ruler check: D > 0, and Spearman's rank correlation between the actual
    dates and the AI of the five held-out texts is -0.8 or lower (older
    texts get higher AI).
2'. For 韓愈 and for 柳宗元 separately: gap at least 0.30 and the 95%
    interval entirely above 0. 0.30 is the old 300-year margin as a share of
    the 1,000 years between the classical (-200) and Mid-Tang (800)
    representative years.
3'. The combined 韓愈+柳宗元 gap is positive at k = 12, and the gap at k = 6
    is at least half the gap at k = 12.
4'. The median AI of 韓愈's 書 and 序 pieces is higher than that of his 表狀
    pieces (point estimate; interval reported), as criterion 4 on 2 December.

6'. Confirmatory run only: 李翱 and 皇甫湜 pooled ("李翱+皇甫湜"): gap
    positive and the 95% interval entirely above 0.

Criteria 1 (sanity check) and 5 (blind test) are unchanged and were already
scored on 2 December. Function-word and content channels and the no_liu and
full variants are reported with no criteria attached.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from .results import (ARCHAIZERS, BOOT_SEED, N_BOOT, REFERENCE_AUTHORS, SHARED_GENRES,
                      spearman, write_tsv)

FRESH = ("李翱", "皇甫湜")         # confirmatory run only (criterion 6')
MARGIN_AI = 0.30
SPEARMAN_BAR = -0.8
MAIN_K = 8


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def chunk_lean(row: dict) -> float:
    return float(row["bits_mid_tang"]) - float(row["bits_classical"])


def weighted_lean(rows: list[dict]) -> float:
    n = np.array([float(r["n_unmasked"]) for r in rows])
    x = np.array([chunk_lean(r) for r in rows])
    return float((n * x).sum() / n.sum())


def heldout_ids(cfg: dict) -> tuple[list[str], list[str], list[str]]:
    """(classical held-out ids, Mid-Tang held-out ids, all held-out ids) from the config."""
    def ids(era):
        h = era.get("heldout", [])
        return [h] if isinstance(h, str) else list(h)
    eras = cfg["era"]
    return ids(eras[0]), ids(eras[-1]), [i for e in eras for i in ids(e)]


def ruler(chunks: list[dict], cfg: dict) -> dict:
    cls_ids, tang_ids, all_ids = heldout_ids(cfg)
    by_text: dict[str, list[dict]] = defaultdict(list)
    for r in chunks:
        if r["role"] == "sanity":
            by_text[r["kr_id"]].append(r)
    missing = [i for i in cls_ids + tang_ids if i not in by_text]
    if missing:
        raise ValueError(f"held-out texts missing from the chunk table: {missing}")
    lean = {i: weighted_lean(rs) for i, rs in by_text.items()}
    C = float(np.mean([lean[i] for i in cls_ids]))
    T = float(np.mean([lean[i] for i in tang_ids]))
    return {"C": C, "T": T, "D": C - T, "text_lean": lean,
            "titles": {i: rs[0]["title"] for i, rs in by_text.items()}}


def ai(lean: float, r: dict) -> float:
    return (lean - r["T"]) / r["D"]


def piece_ai(chunks: list[dict], r: dict) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for c in chunks:
        if c["role"] == "target":
            groups[c["piece_id"]].append(c)
    out = []
    for pid, cs in groups.items():
        c0, lean = cs[0], weighted_lean(cs)
        out.append({"piece_id": pid, "kr_id": c0["kr_id"], "author": c0["author"], "title": c0["title"],
                    "genre_group": c0["genre_group"], "shared_genre": c0["shared_genre"] == "True",
                    "n_chunks": len(cs), "n_unmasked": int(sum(int(c["n_unmasked"]) for c in cs)),
                    "lean": lean, "ai": ai(lean, r)})
    return out


def ruler_check(r: dict, actual: dict[str, float]) -> dict:
    ids = [i for i in r["text_lean"] if i in actual]
    rows = [{"kr_id": i, "title": r["titles"][i], "actual_date": actual[i],
             "lean": r["text_lean"][i], "ai": ai(r["text_lean"][i], r)} for i in ids]
    rho = spearman([x["actual_date"] for x in rows], [x["ai"] for x in rows]) if len(rows) > 2 else float("nan")
    return {"rows": rows, "spearman": rho, "D": r["D"],
            "passed": bool(r["D"] > 0 and rho <= SPEARMAN_BAR)}


def _stats(pieces: list[dict]) -> dict:
    ref: dict[str, list[float]] = defaultdict(list)
    for p in pieces:
        if p["author"] in REFERENCE_AUTHORS:
            ref[p["genre_group"]].append(p["ai"])
    ref_med = {g: float(np.median(v)) for g, v in ref.items()}
    gaps: dict[str, list[float]] = defaultdict(list)
    for p in pieces:
        g = p["genre_group"]
        if g in ref_med:
            gap = p["ai"] - ref_med[g]
            gaps[p["author"]].append(gap)
            if p["author"] in ARCHAIZERS:
                gaps["韓愈+柳宗元"].append(gap)
            if p["author"] in FRESH:
                gaps["李翱+皇甫湜"].append(gap)
    return {"ref": ref_med, "gap": {a: float(np.median(v)) for a, v in gaps.items()},
            "n": {a: len(v) for a, v in gaps.items()}}


def _within(pieces: list[dict], author: str = "韓愈") -> float | None:
    a = [p["ai"] for p in pieces if p["author"] == author and p["genre_group"] in ("書", "序")]
    b = [p["ai"] for p in pieces if p["author"] == author and p["genre_group"] == "表狀"]
    if not a or not b:
        return None
    return float(np.median(a) - np.median(b))


def gaps(pieces: list[dict], n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    target = [p for p in pieces if p["genre_group"] in SHARED_GENRES]
    point = _stats(target)
    by_author: dict[str, list[dict]] = defaultdict(list)
    for p in target:
        by_author[p["author"]].append(p)
    rng = np.random.default_rng(seed)
    boots: dict[str, list[float]] = defaultdict(list)
    bw = []
    for _ in range(n_boot):
        sample = []
        for a, ps in by_author.items():
            idx = rng.integers(0, len(ps), len(ps))
            sample.extend(ps[i] for i in idx)
        st = _stats(sample)
        for a, v in st["gap"].items():
            boots[a].append(v)
        w = _within(sample)
        if w is not None:
            bw.append(w)
    rows = []
    for a, g in sorted(point["gap"].items(), key=lambda kv: -kv[1]):
        b = np.array(boots.get(a, [np.nan]))
        rows.append({"author": a, "n_pieces": point["n"][a], "gap": g,
                     "lo95": float(np.nanpercentile(b, 2.5)), "hi95": float(np.nanpercentile(b, 97.5))})
    bw_ = np.array(bw or [np.nan])
    return {"rows": rows, "reference": point["ref"],
            "within": {"diff": _within(target), "lo95": float(np.nanpercentile(bw_, 2.5)),
                       "hi95": float(np.nanpercentile(bw_, 97.5))}}


def genre_table(pieces: list[dict]) -> list[dict]:
    """Descriptive: character-weighted mean AI per author and shared genre."""
    acc: dict[tuple, list] = defaultdict(lambda: [0.0, 0])
    for p in pieces:
        if p["genre_group"] in SHARED_GENRES:
            a = acc[(p["author"], p["genre_group"])]
            a[0] += p["ai"] * p["n_unmasked"]
            a[1] += p["n_unmasked"]
    return [{"author": a, "genre_group": g, "n_chars": n, "mean_ai": s / n}
            for (a, g), (s, n) in sorted(acc.items())]


def criteria(res: dict) -> dict:
    """res[(k, variant, channel)] -> {'gaps': ..., 'ruler_check': ...}."""
    main = res[(MAIN_K, "main", "full")]
    out = {"1prime_ruler": main["ruler_check"]["passed"]}
    c2 = {}
    for a in ARCHAIZERS:
        r = next((x for x in main["gaps"]["rows"] if x["author"] == a), None)
        c2[a] = bool(r and r["lo95"] > 0 and r["gap"] >= MARGIN_AI)
    out["2prime_gap"] = {**c2, "passed": all(c2.values())}
    g = {}
    for k in (12, 6):
        rows = res.get((k, "main", "full"), {}).get("gaps", {}).get("rows", [])
        r = next((x for x in rows if x["author"] == "韓愈+柳宗元"), None)
        g[k] = r["gap"] if r else None
    out["3prime_masking"] = {"gap_k12": g[12], "gap_k6": g[6],
                             "passed": bool(g[12] is not None and g[6] is not None
                                            and g[12] > 0 and g[6] >= 0.5 * g[12])}
    w = main["gaps"]["within"]
    out["4prime_within"] = {**w, "passed": bool(w["diff"] is not None and w["diff"] > 0)}
    r = next((x for x in main["gaps"]["rows"] if x["author"] == "李翱+皇甫湜"), None)
    if r:
        out["6prime_fresh"] = {"gap": r["gap"], "lo95": r["lo95"], "hi95": r["hi95"],
                               "passed": bool(r["gap"] > 0 and r["lo95"] > 0)}
    return out


def run(results_root: Path, cfg: dict, ks=(12, 8, 6), variants=("main", "no_liu", "full"),
        channels=("full", "function", "content"), log=print) -> dict:
    sanity = read_tsv(results_root / f"k{MAIN_K}_main" / "sanity.tsv")
    actual = {r["kr_id"]: float(r["actual_date"]) for r in sanity}
    res, summary = {}, {"rules": "docs/archaism-index.md (fixed 5 December 2026)", "runs": {}}
    for k in ks:
        for v in variants:
            d = results_root / f"k{k}_{v}"
            if not (d / "chunks_full.tsv").exists():
                continue
            run_sum = {}
            for ch in channels:
                chunks = read_tsv(d / f"chunks_{ch}.tsv")
                r = ruler(chunks, cfg)
                rc = ruler_check(r, actual)
                pieces = piece_ai(chunks, r)
                g = gaps(pieces)
                res[(k, v, ch)] = {"gaps": g, "ruler_check": rc}
                write_tsv(pieces, d / f"index_pieces_{ch}.tsv")
                write_tsv(g["rows"], d / f"index_gaps_{ch}.tsv")
                write_tsv(genre_table(pieces), d / f"index_genres_{ch}.tsv")
                if ch == "full":
                    write_tsv(rc["rows"], d / "index_ruler.tsv")
                run_sum[ch] = {"ruler": {"C": r["C"], "T": r["T"], "D": r["D"], "spearman": rc["spearman"]},
                               "reference": g["reference"], "within_hanyu": g["within"],
                               "gaps": {x["author"]: [round(x["gap"], 3), round(x["lo95"], 3),
                                                      round(x["hi95"], 3), x["n_pieces"]] for x in g["rows"]}}
                log(f"k={k} {v} {ch}: D={r['D']:.3f} rho={rc['spearman']:+.2f}; "
                    + "; ".join(f"{x['author']} {x['gap']:+.2f} [{x['lo95']:+.2f}, {x['hi95']:+.2f}]"
                                for x in g["rows"]))
            summary["runs"][f"k{k}_{v}"] = run_sum
    if (MAIN_K, "main", "full") in res:
        summary["criteria"] = criteria(res)
    (results_root / "index_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                                     encoding="utf-8")
    return summary
