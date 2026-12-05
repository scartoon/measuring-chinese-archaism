"""Command-line entry point: ``archaism <command>`` (or ``python -m archaism``).

Typical full run on your own machine (see docs/pipeline.md):

  archaism fetch-meta                 # KR-Catalog + KR-Gaiji, pinned in manifests/
  archaism catalog                    # -> data/meta/catalog.jsonl
  archaism fetch --all                # every Kanripo text (hours; resumable)
  archaism clean --all                # -> data/clean/<KR_ID>.jsonl
  archaism cbdb-download              # CBDB SQLite (check the licence note)
  archaism link-cbdb                  # -> data/meta/cbdb_links.jsonl
  archaism dates                      # -> data/meta/text_dates.jsonl + dating_report.tsv
  archaism pilot-index                # quotation-masking reference indexes
  archaism pilot-build                # era training sets + test set
  archaism leak-check                 # must report 0 hits before scoring
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def p(*a):
    print(*a, flush=True)


def _paths(args):
    data = Path(args.data)
    return data, data / "kanripo", data / "meta"


def _normalizer(data: Path):
    from .normalize import Normalizer
    gaiji = data / "kanripo" / "KR-Gaiji" / "charlist.org.txt"
    return Normalizer(ROOT / "config", gaiji if gaiji.exists() else None)


# -- metadata repositories ---------------------------------------------------

META_REPOS = ["KR-Catalog", "KR-Gaiji"]


def cmd_fetch_meta(args):
    from .fetch import _git, list_branches
    data, kdir, _ = _paths(args)
    kdir.mkdir(parents=True, exist_ok=True)
    pins = ROOT / "manifests" / "kanripo_meta.tsv"
    rows = {}
    if pins.exists() and args.pinned:
        with pins.open(encoding="utf-8") as fh:
            rows = {r["repo"]: r for r in csv.DictReader(fh, delimiter="\t")}
    out = []
    for repo in META_REPOS:
        dest = kdir / repo
        url = f"https://github.com/kanripo/{repo}.git"
        commit = rows.get(repo, {}).get("commit") or list_branches(repo).get("master")
        if not dest.exists():
            dest.mkdir(parents=True)
            _git("init", "-q", cwd=dest)
            _git("remote", "add", "origin", url, cwd=dest)
        _git("fetch", "-q", "--depth", "1", "origin", commit, cwd=dest)
        _git("checkout", "-q", "FETCH_HEAD", cwd=dest)
        out.append({"repo": repo, "commit": commit})
        p(f"{repo} @ {commit}")
    with pins.open("w", encoding="utf-8") as fh:
        fh.write("repo\tcommit\n" + "".join(f"{r['repo']}\t{r['commit']}\n" for r in out))


def cmd_catalog(args):
    from .catalog import parse_catalog, write_jsonl
    data, kdir, meta = _paths(args)
    entries = parse_catalog(kdir / "KR-Catalog")
    write_jsonl(entries, meta / "catalog.jsonl")
    p(f"{len(entries)} catalog entries -> {meta / 'catalog.jsonl'}")
    p(Counter(e.section[:3] for e in entries))


def _load_catalog(meta: Path):
    from .catalog import read_jsonl
    return {e.kr_id: e for e in read_jsonl(meta / "catalog.jsonl")}


def _pilot_ids(cfg) -> list[str]:
    ids = {t["kr_id"] for t in cfg["test"]["text"]}
    for e in cfg["era"]:
        ids |= set(e.get("include", []))
        from .pilot import heldouts
        ids |= set(heldouts(e))
    return sorted(ids)


def _select_ids(args, catalog) -> list[str]:
    from .pilot import load_config
    if getattr(args, "all", False):
        return sorted(catalog)
    if getattr(args, "pilot", False):
        return _pilot_ids(load_config(Path(args.config)))
    if getattr(args, "ids", None):
        return args.ids
    if getattr(args, "section", None):
        return sorted(k for k in catalog if k.startswith(tuple(args.section)))
    sys.exit("choose --all, --pilot, --section KR4c ..., or --ids KR..")


# -- texts -------------------------------------------------------------------

def cmd_fetch(args):
    from .fetch import fetch_many
    from .pilot import load_config
    data, kdir, meta = _paths(args)
    catalog = _load_catalog(meta) if (meta / "catalog.jsonl").exists() else {}
    ids = _select_ids(args, catalog)
    overrides = {}
    if Path(args.config).exists():
        cfg = load_config(Path(args.config))
        overrides = {t["kr_id"]: t["branch"] for t in cfg["test"]["text"] if t.get("branch")}
    failed = fetch_many(ids, kdir / "texts", ROOT / args.manifest, workers=args.workers,
                        pinned=args.pinned, refresh=args.refresh, branch_overrides=overrides, log=p)
    p(f"done; {len(failed)} failed" + (f": {' '.join(failed[:20])}" if failed else ""))


def _clean_one(job):
    kid, src, dst, data = job
    from .mandoku import split_pieces, write_pieces
    norm = _normalizer(Path(data))
    pieces = split_pieces(kid, Path(src), norm)
    write_pieces(pieces, Path(dst))
    return kid, len(pieces), sum(len(x.text) for x in pieces)


def cmd_clean(args):
    data, kdir, meta = _paths(args)
    texts = kdir / "texts"
    have = sorted(d.name for d in texts.iterdir() if d.is_dir() and not d.name.startswith("."))
    if args.all:
        ids = have
    else:
        ids = [i for i in (args.ids or []) if i in have]
        if args.pilot:
            from .pilot import load_config
            ids = [i for i in _pilot_ids(load_config(Path(args.config))) if i in have]
    jobs = [(k, str(texts / k), str(data / "clean" / f"{k}.jsonl"), str(data)) for k in ids
            if args.refresh or not (data / "clean" / f"{k}.jsonl").exists()]
    total = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, (kid, n, chars) in enumerate(pool.map(_clean_one, jobs, chunksize=4), 1):
            total += chars
            if i % 200 == 0 or i == len(jobs):
                p(f"cleaned {i}/{len(jobs)} ({total:,} characters so far)")
    p(f"{len(jobs)} texts cleaned into {data / 'clean'}")


def cmd_pieces_report(args):
    from .genre import tag
    from .mandoku import read_pieces
    data, _, _ = _paths(args)
    for kid in args.ids:
        ps = read_pieces(data / "clean" / f"{kid}.jsonl")
        groups = Counter()
        for x in ps:
            fine, group, src = tag(x["title"], x["section"])
            groups[group or "(untagged)"] += 1
            if args.verbose:
                p(f"{x['piece_id']}\t{x['section']}\t{x['title']}\t{fine}\t{group}\t{src}\t"
                  f"{x['n_chars']}\t{x['text'][:24]}")
        p(f"{kid}: {len(ps)} pieces, {sum(x['n_chars'] for x in ps):,} characters; "
          f"genre groups {dict(groups.most_common())}")


def cmd_orthography(args):
    """Characters whose frequency differs sharply between witnesses (e.g. SBCK
    and WYG): candidates for config/variants.tsv."""
    from .fetch import read_manifest
    from .mandoku import read_pieces
    data, _, _ = _paths(args)
    man = read_manifest(ROOT / args.manifest)
    freq: dict[str, Counter] = defaultdict(Counter)
    for kid, row in man.items():
        path = data / "clean" / f"{kid}.jsonl"
        if path.exists():
            for x in read_pieces(path):
                freq[row["branch"]].update(x["text"])
    a, b = freq.get(args.a, Counter()), freq.get(args.b, Counter())
    ta, tb = sum(a.values()) or 1, sum(b.values()) or 1
    rows = []
    for ch in set(a) | set(b):
        fa, fb = a[ch] / ta, b[ch] / tb
        if a[ch] + b[ch] < args.min_count:
            continue
        ratio = (fa + 1e-7) / (fb + 1e-7)
        rows.append((max(ratio, 1 / ratio), ch, a[ch], b[ch]))
    rows.sort(reverse=True)
    p(f"{args.a}: {ta:,} chars; {args.b}: {tb:,} chars. Top skewed characters:")
    p("char\tcount_" + args.a + "\tcount_" + args.b + "\tratio")
    for r, ch, ca, cb in rows[:args.top]:
        p(f"{ch}\t{ca}\t{cb}\t{r:.1f}")


# -- dating ------------------------------------------------------------------

def cmd_cbdb_download(args):
    from .cbdb import download
    data, _, _ = _paths(args)
    db = download(data / "cbdb", url=args.url, sha256=args.sha256, log=p)
    p(f"CBDB at {db}")


def _find_db(data: Path) -> Path:
    cands = sorted((data / "cbdb").glob("*.sqlite3")) + sorted((data / "cbdb").glob("*.db"))
    if not cands:
        sys.exit("no CBDB database under data/cbdb: run `archaism cbdb-download` first")
    return cands[-1]


def cmd_link_cbdb(args):
    from .cbdb import CBDB, link_person, load_person_overrides
    from .dating import dynasty_span, load_dynasties
    from .catalog import role_class
    data, _, meta = _paths(args)
    catalog = _load_catalog(meta)
    db = CBDB(Path(args.db) if args.db else _find_db(data))
    dyn = load_dynasties(ROOT / "config" / "dynasties.tsv")
    over = load_person_overrides(ROOT / "config" / "person_overrides.tsv")
    norm = _normalizer(data)
    seen, links = set(), []
    status = Counter()
    for e in catalog.values():
        for person in e.persons:
            if role_class(person.function) not in ("author", "translator"):
                continue
            pdyn = person.dynasty or e.dynasty
            key = (person.name, pdyn)
            if key in seen:
                continue
            seen.add(key)
            if key in over:
                o = over[key]
                rec = {"name": person.name, "catalog_dynasty": pdyn, "status": "override",
                       "personid": int(o["cbdb_personid"]) if o.get("cbdb_personid") else None,
                       "birth": int(o["birth"]) if o.get("birth") else None,
                       "death": int(o["death"]) if o.get("death") else None,
                       "note": o.get("note", "")}
            else:
                span, _ = dynasty_span(pdyn, dyn)
                rec = asdict(link_person(db, person.name, span, pdyn, e.title,
                                         person.birth, person.death, norm))
            status[rec["status"]] += 1
            links.append(rec)
    out = meta / "cbdb_links.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for r in links:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    p(f"{len(links)} author/translator persons linked: {dict(status)} -> {out}")
    p("Settle 'ambiguous' and 'none' rows that matter in config/person_overrides.tsv.")


def cmd_dates(args):
    from .dating import date_text, load_disputed, load_dynasties, load_overrides, write_dates
    data, _, meta = _paths(args)
    catalog = _load_catalog(meta)
    links = {}
    lp = meta / "cbdb_links.jsonl"
    if lp.exists():
        for line in lp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            links[(r["name"], r["catalog_dynasty"])] = r
    else:
        p("no CBDB links yet: dates come from catalog only, so nothing reaches Tier A")
    dyn = load_dynasties(ROOT / "config" / "dynasties.tsv")
    over = load_overrides(ROOT / "config" / "date_overrides.tsv")
    disp = load_disputed(ROOT / "config" / "disputed.tsv")
    dates = [date_text(e, links, dyn, over, disp) for e in catalog.values()]
    write_dates(dates, meta / "text_dates.jsonl")
    tiers = Counter(d.tier for d in dates)
    flags = Counter(f for d in dates for f in d.flags)
    with (meta / "dating_report.tsv").open("w", encoding="utf-8") as fh:
        fh.write("kr_id\ttitle\ttier\tdate_lo\tdate_hi\trule\tauthors\tflags\n")
        for d in dates:
            fh.write(f"{d.kr_id}\t{d.title}\t{d.tier}\t{d.date_lo}\t{d.date_hi}\t{d.rule}\t"
                     f"{','.join(d.authors)}\t{','.join(d.flags)}\n")
    p(f"{len(dates)} texts dated: tiers {dict(tiers)}")
    p(f"flags: {dict(flags.most_common())}")
    p(f"-> {meta / 'text_dates.jsonl'} and {meta / 'dating_report.tsv'}")


# -- pilot -------------------------------------------------------------------

def _corpus(args):
    from .dating import read_dates
    from .pilot import Corpus
    data, _, meta = _paths(args)
    return Corpus(data=data, catalog=_load_catalog(meta), dates=read_dates(meta / "text_dates.jsonl"))


def cmd_pilot_index(args):
    from .pilot import build_reference_indexes, load_config
    cfg = load_config(Path(args.config))
    corpus = _corpus(args)
    for k in args.k or cfg["masking"]["k_values"]:
        build_reference_indexes(corpus, k, cfg["masking"]["cutoffs"], log=p)


def cmd_pilot_build(args):
    from .pilot import build_eras, build_test, load_config
    cfg = load_config(Path(args.config))
    corpus = _corpus(args)
    for k in args.k or cfg["masking"]["k_values"]:
        for variant in args.variant:
            build_eras(cfg, corpus, k, variant=variant, log=p)
        if "main" in args.variant:
            build_test(cfg, corpus, k, log=p)


def cmd_leak_check(args):
    from .pilot import leak_check, load_config
    cfg = load_config(Path(args.config))
    data, _, _ = _paths(args)
    total = 0
    for k in args.k or cfg["masking"]["k_values"]:
        total += leak_check(cfg, data, k, write_exclusions=args.write_exclusions, log=p)
    if total:
        p(f"LEAK CHECK FAILED: {total} hits. Scoring is blocked until each is explained "
          f"(pilot rule 3). See leak_report.tsv; --write-exclusions drops the training pieces.")
        sys.exit(1)
    p("leak check passed: no 8-character overlap between test and training text")


def cmd_blind_pairs(args):
    from .blind import draw_pairs, write_outputs
    data, _, _ = _paths(args)
    pairs, key = draw_pairs(data, log=p)
    write_outputs(pairs, key, ROOT, data, log=p)



# ---------------------------------------------------------------------------
# Scoring (pilot-plan.md steps 2, 4, 5)

def _fw(data):
    from .score import load_function_words
    return load_function_words(Path("config/function_words.txt"), _normalizer(data))


def cmd_train_lms(args):
    from .pilot import load_config
    from .score import train_models
    cfg = load_config(Path(args.config))
    data, _, _ = _paths(args)
    fw = _fw(data)
    for k in args.k or cfg["masking"]["k_values"]:
        for variant in args.variant:
            train_models(data, k, fw, variant, workers=args.workers, log=p)


def cmd_score(args):
    from .pilot import load_config
    from .score import score_all
    cfg = load_config(Path(args.config))
    data, _, _ = _paths(args)
    fw = _fw(data)
    eras = [e["name"] for e in cfg["era"]]
    for k in args.k or cfg["masking"]["k_values"]:
        for variant in args.variant:
            # the robustness variants are trained at the default k only and
            # score the default-k test set
            out = score_all(data, k, eras, fw, variant, subset=args.subset, workers=args.workers, log=p)
            p(f"-> {out}")


RESULTS_ROOT = Path("results")


def _results_dir(k, variant):
    return RESULTS_ROOT / f"k{k}_{variant}"


def cmd_index(args):
    """Archaism index (docs/archaism-index.md), computed from the result tables."""
    from .index import run
    from .pilot import load_config
    cfg = load_config(Path(args.config))
    summary = run(RESULTS_ROOT, cfg, log=p)
    c = summary.get("criteria")
    if c:
        p(json.dumps(c, ensure_ascii=False, indent=1))
    return 0


def cmd_sanity(args):
    from .dating import read_dates
    from .pilot import load_config
    from .results import chunk_table, load_scores, sanity_check, write_tsv
    from .score import read_test
    import numpy as np
    cfg = load_config(Path(args.config))
    data, _, meta = _paths(args)
    k = args.k or cfg["masking"]["default_k"]
    years = np.array([e["rep_year"] for e in cfg["era"]], float)
    z = load_scores(data / "scores" / f"k{k}" / args.variant / f"surprisal_{args.subset}.npz")
    rows = chunk_table(z, read_test(data, k), years, "full")
    res = sanity_check(rows, cfg, read_dates(meta / "text_dates.jsonl"))
    out = _results_dir(k, args.variant)
    write_tsv(res["rows"], out / "sanity.tsv")
    (out / "sanity.json").write_text(json.dumps({"spearman": res["spearman"], "passed": res["passed"]},
                                                indent=1) + "\n", encoding="utf-8")
    for r in res["rows"]:
        p(f"{r['title']}: actual {r['actual_date']:.0f}, linguistic {r['linguistic_date']:.0f} "
          f"(IQR {r['q25']:.0f} to {r['q75']:.0f}), {r['assigned_era']} (true {r['true_era']})"
          f"{'' if r['era_ok'] else '  <-- WRONG ERA'}")
    p(f"Spearman {res['spearman']:.3f}; sanity check {'PASSED' if res['passed'] else 'FAILED'}")
    return 0 if res["passed"] else 1


def cmd_results(args):
    from .pilot import load_config
    from .results import chunk_table, load_scores, piece_table, relative_gaps, write_tsv
    from .score import CHANNELS, read_test
    import numpy as np
    cfg = load_config(Path(args.config))
    data, _, _ = _paths(args)
    gate = _results_dir(cfg["masking"]["default_k"], "main") / "sanity.json"
    if not args.force and not (gate.exists() and json.loads(gate.read_text())["passed"]):
        p(f"sanity check has not passed ({gate}); nothing else runs until it does (pilot-plan.md step 2)")
        return 1
    years = np.array([e["rep_year"] for e in cfg["era"]], float)
    for k in args.k or cfg["masking"]["k_values"]:
        for variant in args.variant:
            z = load_scores(data / "scores" / f"k{k}" / variant / "surprisal_all.npz")
            recs = read_test(data, k)
            out = _results_dir(k, variant)
            summary = {}
            for ch in CHANNELS:
                chunks = chunk_table(z, recs, years, ch)
                pieces = piece_table(chunks)
                write_tsv(chunks, out / f"chunks_{ch}.tsv")
                write_tsv(pieces, out / f"pieces_{ch}.tsv")
                g = relative_gaps(pieces)
                write_tsv(g["rows"], out / f"gaps_{ch}.tsv")
                summary[ch] = {"reference": g["reference"], "within_hanyu": g["within"],
                               "gaps": {r["author"]: [round(r["gap"]), round(r["lo95"]), round(r["hi95"]), r["n_pieces"]]
                                        for r in g["rows"]}}
                p(f"k={k} {variant} {ch}: " + "; ".join(f"{r['author']} {r['gap']:+.0f} "
                                                       f"[{r['lo95']:+.0f}, {r['hi95']:+.0f}]" for r in g["rows"]))
            (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8")
    return 0


def cmd_blind(args):
    from .pilot import load_config
    from .results import blind_test
    cfg = load_config(Path(args.config))
    data, _, _ = _paths(args)
    res = blind_test(data, cfg["masking"]["default_k"], log=p)
    out = data / "pilot" / "blind" / "results.json"
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    st = res["strata"]
    p(f"blind test: {res['hits']} of {res['n']} correct (chance p = {res['p']:.4f}); famous "
      f"{st['famous']['hits']}/{st['famous']['n']}, obscure {st['obscure']['hits']}/{st['obscure']['n']}; "
      f"{'PASSED' if res['passed'] else 'FAILED'}. Per-pair results (reveal the key): {out}")
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(prog="archaism", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--config", default=str(ROOT / "config" / "pilot.toml"))
    ap.add_argument("--manifest", default="manifests/kanripo_editions.tsv")
    ap.add_argument("--results", default="results",
                    help="folder for result tables (the confirmatory run uses results/confirm)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("fetch-meta", help="fetch KR-Catalog and KR-Gaiji")
    s.add_argument("--pinned", action="store_true", help="use commits in manifests/kanripo_meta.tsv")
    s.set_defaults(fn=cmd_fetch_meta)
    sub.add_parser("catalog", help="parse KR-Catalog").set_defaults(fn=cmd_catalog)

    def selectors(s):
        s.add_argument("--all", action="store_true")
        s.add_argument("--pilot", action="store_true", help="texts named in config/pilot.toml")
        s.add_argument("--section", nargs="*", help="catalog sections, e.g. KR4c KR3l")
        s.add_argument("--ids", nargs="*")
        s.add_argument("--workers", type=int, default=8)
        s.add_argument("--refresh", action="store_true")

    s = sub.add_parser("fetch", help="fetch Kanripo texts")
    selectors(s)
    s.add_argument("--pinned", action="store_true", help="fetch the exact commits in the manifest")
    s.set_defaults(fn=cmd_fetch)
    s = sub.add_parser("clean", help="clean and split fetched texts")
    selectors(s)
    s.set_defaults(fn=cmd_clean)
    s = sub.add_parser("pieces-report", help="show piece titles and genre tags")
    s.add_argument("ids", nargs="+")
    s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(fn=cmd_pieces_report)
    s = sub.add_parser("orthography-report", help="glyph habits that differ between witnesses")
    s.add_argument("--a", default="SBCK")
    s.add_argument("--b", default="WYG")
    s.add_argument("--min-count", type=int, default=30)
    s.add_argument("--top", type=int, default=80)
    s.set_defaults(fn=cmd_orthography)

    s = sub.add_parser("cbdb-download", help="download a CBDB SQLite release")
    s.add_argument("--url")
    s.add_argument("--sha256")
    s.set_defaults(fn=cmd_cbdb_download)
    s = sub.add_parser("link-cbdb", help="link catalog authors to CBDB")
    s.add_argument("--db")
    s.set_defaults(fn=cmd_link_cbdb)
    sub.add_parser("dates", help="date ranges, tiers and flags").set_defaults(fn=cmd_dates)

    for name, fn, hlp in [("pilot-index", cmd_pilot_index, "build masking reference indexes"),
                          ("pilot-build", cmd_pilot_build, "build era training sets and test set")]:
        s = sub.add_parser(name, help=hlp)
        s.add_argument("--k", type=int, nargs="*")
        if name == "pilot-build":
            s.add_argument("--variant", nargs="*", default=["main"],
                           choices=["main", "full", "no_liu"],
                           help="main = equal sizes (default); full = all available text; "
                                "no_liu = Mid-Tang without 劉禹錫")
        s.set_defaults(fn=fn)
    sub.add_parser("blind-pairs", help="draw the blind pairwise test (fixed rule and seed)"
                   ).set_defaults(fn=cmd_blind_pairs)
    s = sub.add_parser("train-lms", help="train KenLM era models (needs KENLM_BIN)")
    s.add_argument("--k", type=int, nargs="*")
    s.add_argument("--variant", nargs="*", default=["main"], choices=["main", "full", "no_liu"])
    s.add_argument("--workers", type=int, default=4)
    s.set_defaults(fn=cmd_train_lms)
    s = sub.add_parser("score", help="surprisal of every test chunk under every model")
    s.add_argument("--k", type=int, nargs="*")
    s.add_argument("--variant", nargs="*", default=["main"], choices=["main", "full", "no_liu"])
    s.add_argument("--subset", choices=["sanity", "all"], default="all")
    s.add_argument("--workers", type=int, default=4)
    s.set_defaults(fn=cmd_score)
    s = sub.add_parser("sanity", help="sanity check on the held-out texts (must pass first)")
    s.add_argument("--k", type=int)
    s.add_argument("--variant", default="main")
    s.add_argument("--subset", choices=["sanity", "all"], default="sanity")
    s.set_defaults(fn=cmd_sanity)
    s = sub.add_parser("results", help="linguistic dates, relative gaps, bootstrap")
    s.add_argument("--k", type=int, nargs="*")
    s.add_argument("--variant", nargs="*", default=["main"], choices=["main", "full", "no_liu"])
    s.add_argument("--force", action="store_true", help="run even if the sanity check has not passed")
    s.set_defaults(fn=cmd_results)
    sub.add_parser("blind", help="score the blind pairwise test").set_defaults(fn=cmd_blind)
    sub.add_parser("index", help="archaism index from the result tables (docs/archaism-index.md)"
                   ).set_defaults(fn=cmd_index)
    s = sub.add_parser("leak-check", help="8-character leak check (pilot rule 3)")
    s.add_argument("--k", type=int, nargs="*")
    s.add_argument("--write-exclusions", action="store_true")
    s.set_defaults(fn=cmd_leak_check)

    args = ap.parse_args(argv)
    global RESULTS_ROOT
    RESULTS_ROOT = Path(args.results)
    sys.exit(args.fn(args) or 0)


if __name__ == "__main__":
    main()
