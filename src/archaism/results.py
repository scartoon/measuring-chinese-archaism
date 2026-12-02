"""From chunk surprisals to the pilot's results (pilot-plan.md steps 2 and 5).

Rules fixed on 2 December 2026, before any model was trained (see
pilot-plan.md, "Scoring rules fixed before scoring"):

Sanity check (step 2). Full channel, k = 8, main models. A held-out text's
linguistic date is the median of its chunk dates; its actual date is the
midpoint of its date range. The era it is assigned to is the era whose
representative year is nearest its linguistic date; its true era is the era
whose window contains its actual date. Pass if every held-out text lands in
its true era or a neighbour, and Spearman's rank correlation between
linguistic and actual dates is at least 0.8.

Relative gap (step 5). Only pieces in the five shared genres. A piece's date
is the median of its chunk dates. The reference for a genre is the median
piece date of the parallel-prose contemporaries 陸贄 and 權德輿 in that genre
(李商隱, later and from another edition, is reported but not used as
reference). A piece's gap is its date minus that reference; an author's gap
is the median of his piece gaps. Negative means older. Uncertainty: 1,000
bootstrap resamples, pieces resampled with replacement within each author,
reference medians recomputed each time; the 95% interval is the 2.5th to
97.5th percentile. Seed 20261202.

Criterion 2 holds if, for 韓愈 and for 柳宗元 separately, the 95% interval
lies below zero and the gap is at least 300 years (the step from the
Mid-Tang to the neighbouring era's representative year). Criterion 3 holds if
the combined 韓愈+柳宗元 gap at k = 6 is at least half the gap at k = 12, with
the same sign. Criterion 4 holds if the median date of 韓愈's 書 and 序
pieces is earlier than that of his 表狀 pieces.

Blind test. Full channel, k = 8, main models, seeds averaged. For each
passage, mean per-character surprisal under Mid-Tang minus under classical;
the passage with the larger value is called the archaizer. Pass: at least 18
of 26 correct, and at least 10 of the 15 obscure pairs correct (the same hit
rate as the overall bar, about two thirds; fewer is treated as "dropping to
chance").
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from .score import CHANNELS, era_weights, read_test

REFERENCE_AUTHORS = ("陸贄", "權德輿")
ARCHAIZERS = ("韓愈", "柳宗元")
SHARED_GENRES = ("書", "序", "記", "碑誌", "表狀")
BOOT_SEED = 20261202
N_BOOT = 1000
MARGIN = 300
BLIND_BAR = 18
OBSCURE_BAR = 10


def load_scores(path: Path) -> dict:
    z = np.load(path, allow_pickle=False)
    return {k: z[k] for k in z.files}


def chunk_table(z: dict, recs: list[dict], years: np.ndarray, channel: str = "full") -> list[dict]:
    """One row per chunk: seed-averaged surprisal per era and the chunk date."""
    ci = list(z["channels"]).index(channel)
    S = np.nanmean(z["S"][:, :, :, ci], axis=2)          # chunk x era
    dates = era_weights(S) @ years
    by_key = {(r["piece_id"], int(r["chunk"])): r for r in recs}
    rows = []
    for i, (pid, ch) in enumerate(zip(z["piece_id"], z["chunk"])):
        r = by_key[(str(pid), int(ch))]
        n = max(int(z["n_unmasked"][i]), 1)
        row = {"piece_id": r["piece_id"], "chunk": int(ch), "kr_id": r["kr_id"], "author": r["author"],
               "role": r["role"], "title": r["title"], "genre_group": r["genre_group"],
               "shared_genre": bool(r.get("shared_genre")), "n_unmasked": int(z["n_unmasked"][i]),
               "date": float(dates[i])}
        for ei, era in enumerate(z["eras"]):
            row[f"bits_{era}"] = float(S[i, ei] / n)
        rows.append(row)
    return rows


def piece_table(chunks: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for c in chunks:
        groups[c["piece_id"]].append(c)
    out = []
    for pid, cs in groups.items():
        d = np.array([c["date"] for c in cs])
        c0 = cs[0]
        out.append({"piece_id": pid, "kr_id": c0["kr_id"], "author": c0["author"], "role": c0["role"],
                    "title": c0["title"], "genre_group": c0["genre_group"],
                    "shared_genre": c0["shared_genre"], "n_chunks": len(cs),
                    "n_unmasked": int(sum(c["n_unmasked"] for c in cs)),
                    "date_median": float(np.median(d)), "date_mean": float(d.mean()),
                    "date_q25": float(np.percentile(d, 25)), "date_q75": float(np.percentile(d, 75))})
    return out


# ---------------------------------------------------------------------------
# Sanity check

def ranks(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(1, len(x) + 1)
    for v in np.unique(x):                       # average ranks for ties
        idx = x == v
        r[idx] = r[idx].mean()
    return r


def spearman(a, b) -> float:
    ra, rb = ranks(np.asarray(a, float)), ranks(np.asarray(b, float))
    return float(np.corrcoef(ra, rb)[0, 1])


def nearest_era(year: float, eras: list[dict]) -> int:
    return int(np.argmin([abs(year - e["rep_year"]) for e in eras]))


def containing_era(year: float, eras: list[dict]) -> int:
    for i, e in enumerate(eras):
        if e["lo"] <= year <= e["hi"]:
            return i
    return int(np.argmin([min(abs(year - e["lo"]), abs(year - e["hi"])) for e in eras]))


def sanity_check(chunks: list[dict], cfg: dict, dates: dict) -> dict:
    eras = cfg["era"]
    by_text: dict[str, list[float]] = defaultdict(list)
    for c in chunks:
        if c["role"] == "sanity":
            by_text[c["kr_id"]].append(c["date"])
    rows = []
    for kid, ds in sorted(by_text.items()):
        td = dates[kid]
        actual = td.mid
        ling = float(np.median(ds))
        a, t = nearest_era(ling, eras), containing_era(actual, eras)
        rows.append({"kr_id": kid, "title": td.title, "n_chunks": len(ds), "actual_date": actual,
                     "linguistic_date": ling, "q25": float(np.percentile(ds, 25)),
                     "q75": float(np.percentile(ds, 75)), "true_era": eras[t]["name"],
                     "assigned_era": eras[a]["name"], "era_ok": abs(a - t) <= 1})
    rho = spearman([r["actual_date"] for r in rows], [r["linguistic_date"] for r in rows])
    return {"rows": rows, "spearman": rho,
            "passed": bool(rows) and all(r["era_ok"] for r in rows) and rho >= 0.8}


# ---------------------------------------------------------------------------
# Relative gap

def _gap_stats(pieces: list[dict]) -> dict:
    ref: dict[str, list[float]] = defaultdict(list)
    for p in pieces:
        if p["author"] in REFERENCE_AUTHORS:
            ref[p["genre_group"]].append(p["date_median"])
    ref_med = {g: float(np.median(v)) for g, v in ref.items()}
    gaps: dict[str, list[float]] = defaultdict(list)
    for p in pieces:
        g = p["genre_group"]
        if g in ref_med:
            gap = p["date_median"] - ref_med[g]
            gaps[p["author"]].append(gap)
            if p["author"] in ARCHAIZERS:
                gaps["韓愈+柳宗元"].append(gap)
    return {"ref": ref_med, "gap": {a: float(np.median(v)) for a, v in gaps.items()},
            "n": {a: len(v) for a, v in gaps.items()}}


def within_author(pieces: list[dict], author: str = "韓愈") -> float | None:
    a = [p["date_median"] for p in pieces if p["author"] == author and p["genre_group"] in ("書", "序")]
    b = [p["date_median"] for p in pieces if p["author"] == author and p["genre_group"] == "表狀"]
    if not a or not b:
        return None
    return float(np.median(a) - np.median(b))


def relative_gaps(pieces: list[dict], n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    target = [p for p in pieces if p["role"] == "target" and p["genre_group"] in SHARED_GENRES]
    point = _gap_stats(target)
    point_within = within_author(target)
    by_author: dict[str, list[dict]] = defaultdict(list)
    for p in target:
        by_author[p["author"]].append(p)
    rng = np.random.default_rng(seed)
    boots: dict[str, list[float]] = defaultdict(list)
    boots_within = []
    for _ in range(n_boot):
        sample = []
        for a, ps in by_author.items():
            idx = rng.integers(0, len(ps), len(ps))
            sample.extend(ps[i] for i in idx)
        st = _gap_stats(sample)
        for a, v in st["gap"].items():
            boots[a].append(v)
        w = within_author(sample)
        if w is not None:
            boots_within.append(w)
    rows = []
    for a, g in sorted(point["gap"].items(), key=lambda kv: kv[1]):
        b = np.array(boots.get(a, [np.nan]))
        rows.append({"author": a, "n_pieces": point["n"][a], "gap": g,
                     "lo95": float(np.nanpercentile(b, 2.5)), "hi95": float(np.nanpercentile(b, 97.5))})
    bw = np.array(boots_within or [np.nan])
    return {"rows": rows, "reference": point["ref"],
            "within": {"diff": point_within, "lo95": float(np.nanpercentile(bw, 2.5)),
                       "hi95": float(np.nanpercentile(bw, 97.5))}}


def criteria_2(gap_rows: list[dict]) -> dict:
    out = {}
    for a in ARCHAIZERS:
        r = next((x for x in gap_rows if x["author"] == a), None)
        out[a] = bool(r and r["hi95"] < 0 and r["gap"] <= -MARGIN)
    out["passed"] = all(out[a] for a in ARCHAIZERS)
    return out


# ---------------------------------------------------------------------------
# Blind test

def binom_tail(k: int, n: int) -> float:
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


def blind_test(data: Path, k: int, variant: str = "main", log=print) -> dict:
    """Score the committed blind pairs. Raises if any passage changed since
    the pairs were drawn (its SHA-256 no longer matches)."""
    import kenlm
    from .score import char_surprisal, load_function_words, model_root
    bdir = data / "pilot" / "blind"
    pairs = [r for r in csv.DictReader((l for l in (bdir / "blind_pairs.tsv").open(encoding="utf-8")
                                        if not l.startswith("#")), delimiter="\t")]
    key = {int(r["pair"]): r for r in csv.DictReader((bdir / "answer_key.txt").open(encoding="utf-8"),
                                                     delimiter="\t")}
    recs = {(r["piece_id"], int(r["chunk"])): r for r in read_test(data, k)}
    for p in pairs:
        for s in "AB":
            r = recs[(p[f"{s}_piece_id"], int(p[f"{s}_chunk"]))]
            if hashlib.sha256(r["text"].encode("utf-8")).hexdigest() != p[f"{s}_sha256"]:
                raise RuntimeError(f"pair {p['pair']} side {s}: passage changed since the draw")
    log(f"all {2 * len(pairs)} blind passages match their committed hashes")
    root = model_root(data, k, variant)
    seeds = sorted({q.name.split(".")[0] for q in root.glob("mid_tang/seed*.full.klm")})
    models = {era: [kenlm.Model(str(root / era / f"{s}.full.klm")) for s in seeds]
              for era in ("mid_tang", "classical")}
    fw = load_function_words(Path("config/function_words.txt"))
    results = []
    for p in pairs:
        side = {}
        for s in "AB":
            r = recs[(p[f"{s}_piece_id"], int(p[f"{s}_chunk"]))]
            per = {era: np.nanmean([char_surprisal(m, r["text"], r["masked"], "full", fw) for m in ms], axis=0)
                   for era, ms in models.items()}
            diff = per["mid_tang"] - per["classical"]         # bits toward classical, per character
            ok = ~np.isnan(diff)
            is_fw = np.array([c in fw for c in r["text"]])
            top = np.argsort(-np.where(ok, diff, -np.inf))[:10]
            side[s] = {"score": float(np.nanmean(diff)),
                       "function_share": float(np.nansum(diff[is_fw & ok]) / np.nansum(diff[ok]))
                       if np.nansum(diff[ok]) else float("nan"),
                       "bits_function": float(np.nansum(diff[is_fw & ok])),
                       "bits_content": float(np.nansum(diff[~is_fw & ok])),
                       "top": [(r["text"][max(0, i - 2):i + 3], r["text"][i], round(float(diff[i]), 2)) for i in top]}
        call = "A" if side["A"]["score"] > side["B"]["score"] else "B"
        truth = key[int(p["pair"])]["archaizer"]
        results.append({"pair": int(p["pair"]), "stratum": p["stratum"], "genre": p["genre"],
                        "call": call, "truth": truth, "correct": call == truth,
                        "score_A": side["A"]["score"], "score_B": side["B"]["score"],
                        "A": side["A"], "B": side["B"]})
    n = len(results)
    hits = sum(r["correct"] for r in results)
    strata = {}
    for st in ("famous", "obscure"):
        rs = [r for r in results if r["stratum"] == st]
        h = sum(r["correct"] for r in rs)
        strata[st] = {"n": len(rs), "hits": h, "p": binom_tail(h, len(rs)) if rs else float("nan")}
    passed = hits >= BLIND_BAR and strata["obscure"]["hits"] >= OBSCURE_BAR
    return {"n": n, "hits": hits, "p": binom_tail(hits, n), "strata": strata, "passed": passed,
            "pairs": results}


# ---------------------------------------------------------------------------
# Output

def write_tsv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(rows[0])
    with path.open("w", encoding="utf-8") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
