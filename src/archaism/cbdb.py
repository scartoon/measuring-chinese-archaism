"""Link catalog persons to the China Biographical Database (CBDB).

CBDB is distributed as an SQLite file (see ``archaism cbdb-download``). Its
academic release is CC BY-NC-SA 4.0; data newer than the current standalone
release falls under stricter CBDB-specific terms. Nothing derived from CBDB is
committed to this repository: the linked table lives under ``data/``.

Tables used (CBDB schema): BIOG_MAIN (c_personid, c_name_chn, c_birthyear,
c_deathyear, c_index_year, c_dy, c_fl_earliest_year, c_fl_latest_year),
ALTNAME_DATA (c_personid, c_alt_name_chn), DYNASTIES (c_dy, c_dynasty_chn,
c_start, c_end), and, if present, BIOG_TEXT_DATA + TEXT_CODES (person-to-text).

Matching (data-sources.md, "Linking to CBDB"):
1. Candidates: exact name in BIOG_MAIN or ALTNAME_DATA, also trying the name
   without a leading 釋 and with the variant table applied.
2. Keep candidates whose CBDB dynasty overlaps the catalog dynasty's span
   (or whose dates fall in it).
3. One candidate: matched. Several: rank by (a) CBDB person-to-text link to a
   title sharing two or more characters with the catalog title, (b) agreement
   with catalog life dates. A unique top score wins; otherwise "ambiguous" and
   the candidates are written out for a person (or an LLM suggestion that a
   person confirms) to settle in ``config/person_overrides.tsv``.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import urllib.request
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

CONFLICT_YEARS = 10
LATEST_JSON = "https://raw.githubusercontent.com/cbdb-project/cbdb_sqlite/master/latest.json"


def download(dest_dir: Path, url: str | None = None, sha256: str | None = None, log=print) -> Path:
    """Download and unpack a CBDB SQLite release; returns the .sqlite3 path.

    Without ``url``, reads latest.json. Licence note: releases after the
    current standalone release date are not CC BY-NC-SA; pass an explicit
    ``url``/``sha256`` to pin the release you are licensed to use.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    if url is None:
        with urllib.request.urlopen(LATEST_JSON, timeout=60) as r:
            meta = json.load(r)
        url, sha256 = meta["huggingface_url"], meta["sha256"]
        log(f"CBDB latest: {meta.get('sqlite_filename')} generated {meta.get('generated_at_utc')}")
    zpath = dest_dir / Path(url).name
    if not zpath.exists():
        log(f"downloading {url}")
        urllib.request.urlretrieve(url, zpath)
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.endswith((".sqlite3", ".db", ".sqlite"))]
        if not names:
            raise RuntimeError(f"no sqlite file in {zpath}")
        z.extract(names[0], dest_dir)
        db = dest_dir / names[0]
    if sha256:
        h = hashlib.sha256()
        with db.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != sha256:
            # latest.json's checksum may refer to the zip or the db; check both
            hz = hashlib.sha256(zpath.read_bytes()).hexdigest()
            if hz != sha256:
                raise RuntimeError(f"sha256 mismatch for {db}")
    (dest_dir / "RELEASE.json").write_text(json.dumps(
        {"url": url, "sha256": sha256, "file": db.name}, ensure_ascii=False, indent=1))
    return db


@dataclass
class Candidate:
    personid: int
    name: str
    birth: int | None
    death: int | None
    index_year: int | None
    fl_earliest: int | None
    fl_latest: int | None
    dynasty: str
    dy_start: int | None
    dy_end: int | None
    texts: list[str] = field(default_factory=list)
    score: float = 0.0
    text_link: bool = False


@dataclass
class Link:
    name: str
    catalog_dynasty: str
    status: str                  # matched | ambiguous | none | override
    personid: int | None = None
    birth: int | None = None
    death: int | None = None
    index_year: int | None = None
    fl_earliest: int | None = None
    fl_latest: int | None = None
    candidates: list[dict] = field(default_factory=list)
    note: str = ""


def _y(v) -> int | None:
    """CBDB stores unknown years as 0 or NULL."""
    if v in (None, "", 0):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


class CBDB:
    def __init__(self, db_path: Path):
        self.con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        self.con.row_factory = sqlite3.Row
        tables = {r[0].upper() for r in self.con.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        self.has_alt = "ALTNAME_DATA" in tables
        self.has_texts = "BIOG_TEXT_DATA" in tables and "TEXT_CODES" in tables

    def _rows(self, name: str) -> list[sqlite3.Row]:
        q = """SELECT b.c_personid, b.c_name_chn, b.c_birthyear, b.c_deathyear,
                      b.c_index_year, b.c_fl_earliest_year, b.c_fl_latest_year,
                      d.c_dynasty_chn, d.c_start, d.c_end
               FROM BIOG_MAIN b LEFT JOIN DYNASTIES d ON b.c_dy = d.c_dy
               WHERE b.c_name_chn = ?"""
        rows = list(self.con.execute(q, (name,)))
        if self.has_alt:
            q2 = q.replace("WHERE b.c_name_chn = ?",
                           "WHERE b.c_personid IN (SELECT c_personid FROM ALTNAME_DATA WHERE c_alt_name_chn = ?)")
            rows += list(self.con.execute(q2, (name,)))
        return rows

    def texts_of(self, personid: int) -> list[str]:
        if not self.has_texts:
            return []
        q = """SELECT t.c_title_chn FROM BIOG_TEXT_DATA bt JOIN TEXT_CODES t
               ON bt.c_textid = t.c_textid WHERE bt.c_personid = ?"""
        return [r[0] for r in self.con.execute(q, (personid,)) if r[0]]

    def candidates(self, names: list[str]) -> list[Candidate]:
        seen: dict[int, Candidate] = {}
        for n in names:
            for r in self._rows(n):
                pid = r["c_personid"]
                if pid in seen:
                    continue
                seen[pid] = Candidate(
                    personid=pid, name=r["c_name_chn"], birth=_y(r["c_birthyear"]),
                    death=_y(r["c_deathyear"]), index_year=_y(r["c_index_year"]),
                    fl_earliest=_y(r["c_fl_earliest_year"]), fl_latest=_y(r["c_fl_latest_year"]),
                    dynasty=r["c_dynasty_chn"] or "", dy_start=_y(r["c_start"]), dy_end=_y(r["c_end"]))
        return list(seen.values())


def _overlaps(a: tuple[int, int] | None, b: tuple[int, int] | None, slack: int = 30) -> bool:
    if a is None or b is None:
        return True
    return a[0] - slack <= b[1] and b[0] - slack <= a[1]


def _cand_span(c: Candidate) -> tuple[int, int] | None:
    ys = [y for y in (c.birth, c.death, c.index_year, c.fl_earliest, c.fl_latest) if y is not None]
    if ys:
        return min(ys), max(ys)
    if c.dy_start is not None and c.dy_end is not None:
        return c.dy_start, c.dy_end
    return None


def name_variants(name: str, norm=None) -> list[str]:
    out = [name]
    if name.startswith("釋") and len(name) > 2:
        out.append(name[1:])
    if norm is not None:
        out += [norm.char_string(n) for n in list(out)]
    return list(dict.fromkeys(out))


def _date_gap(c: Candidate, cat_birth: int | None, cat_death: int | None) -> int:
    gaps = [abs(a - b) for a, b in ((c.birth, cat_birth), (c.death, cat_death))
            if a is not None and b is not None]
    return max(gaps, default=0)


def link_person(db: CBDB, name: str, dyn_span: tuple[int, int] | None, catalog_dynasty: str,
                title: str = "", cat_birth: int | None = None, cat_death: int | None = None,
                norm=None) -> Link:
    cands = [c for c in db.candidates(name_variants(name, norm))
             if _overlaps(_cand_span(c), dyn_span)]
    link = Link(name=name, catalog_dynasty=catalog_dynasty, status="none")
    for c in cands:
        c.texts = db.texts_of(c.personid)
        if title and any(len(set(title) & set(t)) >= 2 for t in c.texts):
            c.score += 2
            c.text_link = True
        if cat_death is not None and c.death is not None and abs(c.death - cat_death) <= 2:
            c.score += 1
        if cat_birth is not None and c.birth is not None and abs(c.birth - cat_birth) <= 2:
            c.score += 1
        if c.birth is not None or c.death is not None:
            c.score += 0.1   # prefer people with dates when all else is equal
    # No dates and no known dynasty: nothing ties this person to the catalog's
    # dynasty, so keep them only if CBDB links them to the text.
    if dyn_span is not None:
        cands = [c for c in cands if _cand_span(c) is not None or c.text_link]
    if not cands:
        return link
    cands.sort(key=lambda c: c.score, reverse=True)
    best = cands[0]
    unique = len(cands) == 1 or cands[0].score - cands[1].score >= 1
    link.candidates = [{k: v for k, v in asdict(c).items() if k != "texts"} for c in cands[:5]]
    gap = _date_gap(best, cat_birth, cat_death)
    if unique and gap > CONFLICT_YEARS and not best.text_link:
        link.status = "ambiguous"
        link.note = (f"catalog and CBDB life dates differ by {gap} years and no CBDB text "
                     "link confirms the person")
    elif unique:
        link.status = "matched"
        link.personid, link.birth, link.death = best.personid, best.birth, best.death
        link.index_year, link.fl_earliest, link.fl_latest = best.index_year, best.fl_earliest, best.fl_latest
    else:
        link.status = "ambiguous"
    return link


def load_person_overrides(path: Path) -> dict[tuple[str, str], dict]:
    """config/person_overrides.tsv: name, dynasty, cbdb_personid, birth, death, note."""
    out: dict[tuple[str, str], dict] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as fh:
        rows = [r for r in fh if r.strip() and not r.startswith("#")]
    for r in csv.DictReader(rows, delimiter="\t"):
        out[(r["name"], r.get("dynasty", ""))] = r
    return out
