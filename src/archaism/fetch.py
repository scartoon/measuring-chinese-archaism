"""Fetch Kanripo texts from GitHub, one edition (git branch) per text.

Each Kanripo text is a GitHub repository ``kanripo/<KR_ID>`` whose branches
are witnesses (editions): ``SBCK`` (四部叢刊), ``WYG`` (四庫全書 文淵閣),
``T`` (大正藏), ``ZTDZ`` (正統道藏), ``master`` (Kanripo's working text), and
others. The catalog lists only one edition, so the branch list from
``git ls-remote`` is used as the authority on what exists.

Every fetch records the exact commit in ``manifests/kanripo_editions.tsv``
(committed to this repository). Re-running with ``--pinned`` fetches exactly
those commits, so anyone can rebuild the same corpus.
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

GITHUB = "https://github.com/kanripo/{}.git"

# Order of preference among witnesses. Rule 1 of data-sources.md: prefer
# 四部叢刊 or another pre-Qing witness over 四庫. T/CBETA (Buddhist canon) and
# ZTDZ/HFL (Daoist canon) are those collections' base editions. ``master`` is
# Kanripo's own working text and is used only when nothing named exists.
DEFAULT_PREFERENCE = ["SBCK", "T", "CBETA", "ZTDZ", "HFL", "WYG", "master"]
SKIP_BRANCHES = {"_data"}

MANIFEST_FIELDS = ["kr_id", "branch", "commit", "base_edition", "branches_available",
                   "retrieved_utc", "n_files", "han_chars", "note"]

# A branch is a stub (some SBCK branches hold only a placeholder) if it has
# fewer Han characters than this, or if over a quarter of its juan files are
# (nearly) empty; the next preferred branch is then tried. If every branch
# looks like a stub (a genuinely short text), the most preferred one is kept.
MIN_HAN_CHARS = 50
HAN_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U000323af]")


@dataclass
class FetchResult:
    kr_id: str
    branch: str
    commit: str
    base_edition: str
    branches_available: str
    retrieved_utc: str
    n_files: int
    han_chars: int = 0
    note: str = ""

    def row(self) -> dict:
        return {k: getattr(self, k) for k in MANIFEST_FIELDS}


def _git(*args: str, cwd: Path | None = None, timeout: int = 600) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                         timeout=timeout)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout


def list_branches(kr_id: str) -> dict[str, str]:
    """Return {branch: commit} for a Kanripo repository."""
    out = _git("ls-remote", "--heads", GITHUB.format(kr_id), timeout=120)
    branches = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/heads/")
        if name not in SKIP_BRANCHES:
            branches[name] = sha
    return branches


def choose_branch(branches: dict[str, str], preference: list[str]) -> str | None:
    for b in preference:
        if b in branches:
            return b
    return None


BASE_ED_RE = re.compile(r"^#\+PROPERTY:\s*BASEEDITION\s+(\S+)", re.M)
PB_RE = re.compile(r"<pb:KR\w+?_([A-Za-z@]+)_\d")


def _base_edition(dest: Path) -> str:
    """Witness actually transcribed, from page-break tags (the BASEEDITION
    header is sometimes wrong: KR4c0076's WYG branch says SBCK)."""
    header = ""
    for f in [f for f in sorted(dest.glob("*.txt")) if not f.name.startswith(".")][:4]:
        head = f.read_text(encoding="utf-8", errors="replace")[:4000]
        m = PB_RE.search(head)
        if m:
            return m.group(1)
        m = BASE_ED_RE.search(head)
        if m and not header:
            header = m.group(1)
    return header


def _fetch_commit(kr_id: str, commit: str, raw_dir: Path, keep_git: bool) -> Path:
    tmp = raw_dir / f".{kr_id}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    _git("init", "-q", cwd=tmp)
    _git("remote", "add", "origin", GITHUB.format(kr_id), cwd=tmp)
    _git("fetch", "-q", "--depth", "1", "origin", commit, cwd=tmp)
    _git("checkout", "-q", "FETCH_HEAD", cwd=tmp)
    got = _git("rev-parse", "HEAD", cwd=tmp).strip()
    if got != commit:
        raise RuntimeError(f"{kr_id}: fetched {got}, expected {commit}")
    if not keep_git:
        shutil.rmtree(tmp / ".git")
    return tmp


def _han_chars(d: Path) -> tuple[int, float]:
    """Total Han characters, and the share of juan files that are (nearly) empty."""
    counts = [len(HAN_RE.findall(f.read_text(encoding="utf-8", errors="replace")))
              for f in sorted(d.glob("*.txt")) if not f.name.startswith(".") and f.is_file()]
    body = counts[1:] if len(counts) > 1 else counts
    empty = sum(1 for c in body if c < 50) / max(1, len(body))
    return sum(counts), empty


def fetch_one(kr_id: str, raw_dir: Path, preference: list[str] | None = None,
              pinned: tuple[str, str] | None = None, keep_git: bool = False) -> FetchResult:
    """Fetch one text into ``raw_dir/<kr_id>/``.

    ``pinned`` = (branch, commit) fetches exactly that commit; otherwise the
    most preferred branch that is not a stub is fetched.
    """
    preference = preference or DEFAULT_PREFERENCE
    notes = []
    if pinned:
        tries = [pinned]
        available = ""
    else:
        branches = list_branches(kr_id)
        ordered = [b for b in preference if b in branches]
        ordered += sorted(b for b in branches if b not in ordered)  # unknown witnesses last
        if not ordered:
            raise RuntimeError(f"{kr_id}: no branches")
        tries = [(b, branches[b]) for b in ordered]
        available = " ".join(sorted(branches))
    tmp = None
    chosen = None
    for i, (branch, commit) in enumerate(tries):
        tmp = _fetch_commit(kr_id, commit, raw_dir, keep_git)
        n, empty = _han_chars(tmp)
        if (n >= MIN_HAN_CHARS and empty <= 0.25) or pinned:
            chosen = (branch, commit)
            break
        notes.append(f"{branch} incomplete ({n} chars, {empty:.0%} of juan files empty)")
        shutil.rmtree(tmp, ignore_errors=True)
    if chosen is None:          # every witness looks thin: keep the most preferred
        branch, commit = tries[0]
        tmp = _fetch_commit(kr_id, commit, raw_dir, keep_git)
        n, empty = _han_chars(tmp)
        notes = ["all witnesses thin; kept the most preferred"]
    elif notes:
        notes[-1] += ", fell back"
    dest = raw_dir / kr_id
    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    return FetchResult(kr_id=kr_id, branch=branch, commit=commit,
                       base_edition=_base_edition(dest), branches_available=available,
                       retrieved_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       n_files=len([f for f in dest.glob("*.txt") if not f.name.startswith(".")]), han_chars=n, note="; ".join(notes))


def read_manifest(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as fh:
        return {r["kr_id"]: r for r in csv.DictReader(fh, delimiter="\t")}


def write_manifest(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for k in sorted(rows):
            w.writerow({f: rows[k].get(f, "") for f in MANIFEST_FIELDS})


def fetch_many(kr_ids: list[str], raw_dir: Path, manifest: Path, *, workers: int = 8,
               pinned: bool = False, refresh: bool = False,
               preference: list[str] | None = None, branch_overrides: dict[str, str] | None = None,
               log=print) -> list[str]:
    """Fetch texts in parallel; resume-safe. Returns the ids that failed.

    ``branch_overrides`` {kr_id: branch} forces a witness for named texts.
    """
    branch_overrides = branch_overrides or {}
    rows = read_manifest(manifest)
    todo = []
    for k in kr_ids:
        have = (raw_dir / k).is_dir() and k in rows
        if pinned:
            if k not in rows:
                log(f"{k}: not in manifest, cannot pin; skipped")
                continue
            if have and not refresh:
                continue
            todo.append((k, (rows[k]["branch"], rows[k]["commit"])))
        elif refresh or not have:
            todo.append((k, None))
    failed: list[str] = []
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(fetch_one, k, raw_dir,
                            [branch_overrides[k]] if k in branch_overrides else preference, pin): k
                for k, pin in todo}
        for fut in as_completed(futs):
            k = futs[fut]
            try:
                res = fut.result()
                old = rows.get(k, {})
                row = res.row()
                if pinned and old:
                    row["branches_available"] = old.get("branches_available", "")
                rows[k] = row
            except Exception as exc:  # network errors, missing repos
                failed.append(k)
                log(f"{k}: FAILED {exc}")
            done += 1
            if done % 50 == 0 or done == len(todo):
                log(f"fetched {done}/{len(todo)}")
                write_manifest(manifest, rows)
    write_manifest(manifest, rows)
    return failed
