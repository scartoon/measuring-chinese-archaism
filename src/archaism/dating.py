"""Date ranges and reliability tiers for every catalog text.

Kanripo dates people, not texts, so each text gets a date range plus the rule
that produced it (data-sources.md, "Dating rules"):

  rule            range
  life_dates      age 20 to death (birth+20, death)
  death_only      death-40 to death              (proposed here; not in the report)
  birth_only      birth+20 to birth+70           (proposed here)
  floruit         floruit years +-10             (proposed here)
  index_year      CBDB index year +-20
  dynasty         the whole dynasty span (config/dynasties.tsv)
  override        config/date_overrides.tsv (hand rules: classics, compilations)

Tiers:
  A  one author or translator (or several of one generation), linked to CBDB
     with life dates, not compiled, not disputed.
  B  dated only by dynasty, index year or floruit; or an ambiguous CBDB link.
  C  compiled, anonymous, commentary-led, anthology/encyclopedia, or disputed.

Flags record anything a reader should know before trusting a date, e.g.
``catalog_cbdb_mismatch`` (the catalog gives 柳宗元 733-819; CBDB and every
standard reference give 773-819), ``uncertain_dynasty`` (catalog has "唐?"),
``multi_author``, ``no_cbdb_match``.

No date is ever taken from a model's own knowledge.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .catalog import CatalogEntry, Person, role_class

# Sections whose texts are compilations whatever the role says
COMPILED_SECTIONS = {"KR3k": "類書", "KR4h": "總集", "KR2h": "史鈔", "KR2n": "目錄"}


@dataclass
class TextDate:
    kr_id: str
    title: str
    section: str
    date_lo: int | None
    date_hi: int | None
    rule: str
    tier: str
    authors: list[str] = field(default_factory=list)
    cbdb_ids: list[int] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    note: str = ""

    @property
    def mid(self) -> float | None:
        if self.date_lo is None or self.date_hi is None:
            return None
        return (self.date_lo + self.date_hi) / 2


def load_dynasties(path: Path) -> dict[str, tuple[int, int]]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        out[parts[0]] = (int(parts[1]), int(parts[2]))
    return out


PHASE = {"初期": (0, 1 / 3), "早期": (0, 1 / 3), "前半": (0, 1 / 2), "中期": (1 / 3, 2 / 3),
         "後半": (1 / 2, 1), "後期": (2 / 3, 1)}


def dynasty_span(raw: str, dyn: dict[str, tuple[int, int]]) -> tuple[tuple[int, int] | None, bool]:
    """Parse catalog dynasty strings such as 唐, 唐?, 唐後期, 隋 or 唐初期.

    Returns (span, uncertain). Several dynasties are united; 初期/中期/後期
    narrow a dynasty to its first, middle or last third.
    """
    if not raw:
        return None, False
    uncertain = "?" in raw or " or " in raw or "-" in raw
    names = sorted(dyn, key=len, reverse=True)
    spans = []
    i = 0
    while i < len(raw):
        for n in names:
            if raw.startswith(n, i):
                lo, hi = dyn[n]
                rest = raw[i + len(n): i + len(n) + 2]
                if rest in PHASE:
                    a, b = PHASE[rest]
                    lo, hi = round(lo + a * (hi - lo)), round(lo + b * (hi - lo))
                spans.append((lo, hi))
                i += len(n)
                break
        else:
            i += 1
    if not spans:
        return None, True
    return (min(s[0] for s in spans), max(s[1] for s in spans)), uncertain


def load_overrides(path: Path) -> dict[str, dict]:
    """config/date_overrides.tsv: kr_id, date_lo, date_hi, tier, note."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        rows = [r for r in fh if r.strip() and not r.startswith("#")]
    return {r["kr_id"]: r for r in csv.DictReader(rows, delimiter="\t")}


def load_disputed(path: Path) -> tuple[set[str], set[str]]:
    ids, titles = set(), set()
    if not path.exists():
        return ids, titles
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if parts[0].strip():
            ids.add(parts[0].strip())
        elif len(parts) > 1:
            titles.add(parts[1].strip())
    return ids, titles


def person_range(link: dict | None, p: Person) -> tuple[int | None, int | None, str, list[str]]:
    """Date range for one person from CBDB link (preferred) or catalog dates."""
    flags = []
    b = d = idx = fl_lo = fl_hi = None
    if link and link.get("status") in ("matched", "override"):
        b, d, idx = link.get("birth"), link.get("death"), link.get("index_year")
        fl_lo, fl_hi = link.get("fl_earliest"), link.get("fl_latest")
        if p.birth is not None and b is not None and abs(p.birth - b) > 2:
            flags.append("catalog_cbdb_mismatch")
        if p.death is not None and d is not None and abs(p.death - d) > 2:
            flags.append("catalog_cbdb_mismatch")
    else:
        b, d = p.birth, p.death
        if p.floruit is not None:
            fl_lo, fl_hi = p.floruit, p.floruit_end or p.floruit
        if b is not None or d is not None or p.floruit is not None:
            flags.append("catalog_dates_only")
    if b is not None and d is not None and d >= b:
        return b + 20, d, "life_dates", flags
    if d is not None:
        return d - 40, d, "death_only", flags
    if b is not None:
        return b + 20, b + 70, "birth_only", flags
    if fl_lo is not None:
        return fl_lo - 10, (fl_hi or fl_lo) + 10, "floruit", flags
    if idx is not None:
        return idx - 20, idx + 20, "index_year", flags
    return None, None, "", flags


def date_text(e: CatalogEntry, links: dict[tuple[str, str], dict],
              dyn: dict[str, tuple[int, int]], overrides: dict[str, dict],
              disputed: tuple[set[str], set[str]]) -> TextDate:
    flags: list[str] = []
    span, unc = dynasty_span(e.dynasty, dyn)
    if unc:
        flags.append("uncertain_dynasty")
    is_disputed = e.kr_id in disputed[0] or e.title in disputed[1]
    authors = [p for p in e.persons if role_class(p.function) in ("author", "translator")]
    roles = {role_class(p.function) for p in e.persons}
    td = TextDate(kr_id=e.kr_id, title=e.title, section=e.section, date_lo=None, date_hi=None,
                  rule="", tier="C", authors=[p.name for p in authors])
    if e.kr_id in overrides:
        o = overrides[e.kr_id]
        td.date_lo, td.date_hi = int(o["date_lo"]), int(o["date_hi"])
        td.rule, td.tier, td.note = "override", o.get("tier", "C") or "C", o.get("note", "")
        td.flags = flags + (["disputed"] if is_disputed else [])
        if is_disputed:
            td.tier = "C"
        return td
    ranges, rules, linked = [], [], True
    for p in authors:
        pdyn = p.dynasty or e.dynasty
        link = links.get((p.name, pdyn))
        lo, hi, rule, f = person_range(link, p)
        flags += f
        if link and link.get("personid"):
            td.cbdb_ids.append(int(link["personid"]))
        if not link or link.get("status") not in ("matched", "override"):
            linked = False
            flags.append("no_cbdb_match" if not link or link.get("status") == "none" else "ambiguous_cbdb")
        if lo is not None:
            ranges.append((lo, hi))
            rules.append(rule)
    if len(authors) > 1:
        flags.append("multi_author")
    if ranges:
        td.date_lo, td.date_hi = min(r[0] for r in ranges), max(r[1] for r in ranges)
        td.rule = rules[0] if len(set(rules)) == 1 else "+".join(sorted(set(rules)))
    elif span:
        td.date_lo, td.date_hi = span
        td.rule = "dynasty"
    # tiers
    compiled = (e.section in COMPILED_SECTIONS or not authors
                or ("compiler" in roles and not authors))
    if is_disputed:
        td.tier = "C"
        flags.append("disputed")
    elif compiled:
        td.tier = "C"
        flags.append("compiled_or_anonymous")
    elif td.rule == "life_dates" and linked and len(ranges) == len(authors) and \
            (td.date_hi - td.date_lo) <= 120:
        td.tier = "A"
    elif td.date_lo is not None:
        td.tier = "B"
    if "commentator" in roles and e.section.startswith("KR1"):
        flags.append("commentary_in_text")
    td.flags = sorted(set(flags))
    return td


def write_dates(dates: list[TextDate], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for d in dates:
            fh.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")


def read_dates(path: Path) -> dict[str, TextDate]:
    out = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            out[d["kr_id"]] = TextDate(**d)
    return out


def in_era(td: TextDate, era_lo: int, era_hi: int, slack: int = 0) -> bool:
    """True if the whole date range lies inside the era window (plus slack)."""
    if td.date_lo is None or td.date_hi is None:
        return False
    return td.date_lo >= era_lo - slack and td.date_hi <= era_hi + slack
