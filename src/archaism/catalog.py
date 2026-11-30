"""Parse the Kanripo KR-Catalog (org-mode files) into one record per text.

The catalog lives at https://github.com/kanripo/KR-Catalog. Each text is an
org heading of the form ``*** KR4c0048 柳河東集-唐-柳宗元`` followed by a
property drawer, a ``**** 人物`` (persons) section and a ``**** 版本``
(editions) section. Appendices are ``****`` headings with ``:TYPE: appendix``.

Only facts stated in the catalog are recorded here. Nothing is inferred.
Note that catalog life dates can be wrong (柳宗元 is given as 733-819 rather
than 773-819), which is why dates are cross-checked against CBDB later.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

HEAD_RE = re.compile(r"^(\*+)\s+(.*?)\s*$")
PROP_RE = re.compile(r"^\s*:([A-Za-z_]+):\s*(.*?)\s*$")
TEXT_HEAD_RE = re.compile(r"^(KR\d[a-z]\d{4})\s+(.*)$")
RESP_RE = re.compile(r"（([^）]*)）\s*([^,，（]+)")


@dataclass
class Person:
    name: str
    dynasty: str = ""
    function: str = ""
    dates: str = ""          # raw catalog string, e.g. "1130 - 1200", "d. 644", "fl. 713"
    birth: int | None = None
    death: int | None = None
    floruit: int | None = None
    floruit_end: int | None = None


@dataclass
class CatalogEntry:
    kr_id: str
    title: str
    section: str              # e.g. KR4c
    section_label: str        # e.g. 別集類-唐
    source: str = ""          # edition named in the catalog, e.g. 四庫全書 文淵閣版
    extent: str = ""
    resp: str = ""            # raw responsibility line, e.g. （唐）柳宗元,（宋）韓醇
    dynasty: str = ""         # text-level dynasty (Buddhist/Daoist catalogs) or first resp dynasty
    genre: str = ""
    cbeta_id: str = ""
    persons: list[Person] = field(default_factory=list)
    editions: list[str] = field(default_factory=list)
    appendices: list[str] = field(default_factory=list)

    @property
    def primary_authors(self) -> list[Person]:
        return [p for p in self.persons if p.function in AUTHOR_FUNCTIONS]


# Catalog FUNCTION values grouped by what they say about whose language the
# main text is in. "author" and "translator" count as the language's author
# (for a Buddhist translation the translator's Chinese is what we measure).
# "recorder" (語錄 and similar) is the recorder's language but the speaker's
# content; "compiler" and "commentator" are not the author of the main text.
ROLE_CLASSES = {
    "author": {"撰", "著", "作", "述", "奉敕撰", "敕撰", "等撰", "同撰", "撰并注", "撰並註"},
    "translator": {"譯", "等譯", "共譯", "集譯", "同譯", "重譯"},
    "recorder": {"錄", "等錄", "記", "記錄", "集", "編錄", "輯錄", "口述"},
    "compiler": {"編", "等編", "主編", "輯", "纂", "編纂", "重編", "奉敕編", "敕編",
                 "編集", "奉敕纂", "監修", "編次", "校編", "選", "編選"},
    "commentator": {"注", "註", "疏", "箋", "解", "釋", "音義", "集解", "集註", "集注",
                    "考異", "詁訓", "註釋", "音辨", "校", "校正", "校補", "撰校勘記"},
}
AUTHOR_FUNCTIONS = ROLE_CLASSES["author"] | ROLE_CLASSES["translator"]


def role_class(function: str) -> str:
    for cls, funcs in ROLE_CLASSES.items():
        if function in funcs:
            return cls
    return "other" if function else "unknown"


def parse_dates(raw: str) -> tuple[int | None, int | None, int | None]:
    """Return (birth, death, floruit) from a catalog DATES string.

    Handles "1130 - 1200", "d. 644", "b. 1020", "fl. 713". Anything else
    (e.g. "12th cent") gives no years: century guesses are not used.
    """
    # "ca." and a trailing "?" mark approximate years; the years are still used
    # (they are flagged later as catalog dates, superseded by CBDB when linked)
    s = re.sub(r"ca\.\s*", "", raw.strip()).replace("?", "").strip()
    m = re.fullmatch(r"(-?\d{1,4})\s*-\s*(-?\d{1,4})", s)
    if m:
        return int(m.group(1)), int(m.group(2)), None
    m = re.fullmatch(r"d\.\s*(-?\d{1,4})", s)
    if m:
        return None, int(m.group(1)), None
    m = re.fullmatch(r"b\.\s*(-?\d{1,4})", s)
    if m:
        return int(m.group(1)), None, None
    m = re.fullmatch(r"fl\.\s*(-?\d{1,4})(?:\s*-\s*(-?\d{1,4}))?", s)
    if m:
        return None, None, int(m.group(1))
    return None, None, None


def parse_floruit_end(raw: str) -> int | None:
    m = re.fullmatch(r"fl\.\s*-?\d{1,4}\s*-\s*(-?\d{1,4})", raw.strip().replace("?", ""))
    return int(m.group(1)) if m else None


def parse_resp(resp: str) -> list[tuple[str, str]]:
    """（唐）柳宗元,（宋）韓醇 -> [("唐", "柳宗元"), ("宋", "韓醇")]."""
    return [(d.strip(), n.strip()) for d, n in RESP_RE.findall(resp)]


def parse_catalog_file(path: Path) -> list[CatalogEntry]:
    entries: list[CatalogEntry] = []
    section, section_label = "", ""
    cur: CatalogEntry | None = None
    # context while walking: which level-4 block we are in, and the open person
    block = ""          # "", "人物", "版本", "appendix"
    person: Person | None = None
    in_text_drawer = False
    for line in path.read_text(encoding="utf-8").splitlines():
        h = HEAD_RE.match(line)
        if h:
            level, text = len(h.group(1)), h.group(2)
            person = None
            if level == 2:
                parts = text.split()
                section = parts[0] if parts else ""
                section_label = parts[-1] if len(parts) > 1 else ""
                continue
            if level == 3:
                m = TEXT_HEAD_RE.match(text)
                if not m:
                    cur = None
                    continue
                cur = CatalogEntry(kr_id=m.group(1), title=m.group(2).split("-")[0],
                                   section=section, section_label=section_label)
                entries.append(cur)
                block, in_text_drawer = "", True
                continue
            if cur is None:
                continue
            if level == 4:
                name = text.strip()
                if name.startswith("人物"):
                    block = "人物"
                elif name.startswith("版本"):
                    block = "版本"
                else:
                    block = "appendix"
                    cur.appendices.append(name)
                continue
            if level == 5 and block == "人物":
                person = Person(name=text.strip())
                cur.persons.append(person)
                continue
            if level == 5 and block == "版本":
                cur.editions.append(text.strip())
                continue
            continue
        p = PROP_RE.match(line)
        if not p or cur is None:
            continue
        key, val = p.group(1), p.group(2)
        if key in ("PROPERTIES", "END"):
            if key == "END" and in_text_drawer and block == "":
                in_text_drawer = False
            continue
        if person is not None:
            if key == "DYNASTY":
                person.dynasty = val
            elif key == "FUNCTION":
                person.function = val
            elif key == "DATES":
                person.dates = val
                person.birth, person.death, person.floruit = parse_dates(val)
                person.floruit_end = parse_floruit_end(val)
            continue
        if block == "" and in_text_drawer:
            if key == "SOURCE":
                cur.source = val
            elif key == "EXTENT":
                cur.extent = val
            elif key == "_RESP":
                cur.resp = val
            elif key == "DYNASTY":
                cur.dynasty = val
            elif key == "GENRE":
                cur.genre = val
            elif key == "CBETA_ID":
                cur.cbeta_id = val
            elif key == "BASEEDITION" and val.strip():
                cur.editions.append(val.strip())
    for e in entries:
        if not e.dynasty:
            r = parse_resp(e.resp)
            if r:
                e.dynasty = r[0][0]
            elif e.persons and e.persons[0].dynasty:
                e.dynasty = e.persons[0].dynasty
        for p in e.persons:
            if not p.dynasty:
                p.dynasty = e.dynasty if e.section.startswith(("KR5", "KR6")) else p.dynasty
    return entries


def parse_catalog(catalog_dir: Path) -> list[CatalogEntry]:
    files = sorted((catalog_dir / "KR").glob("KR[0-9][a-z].txt"))
    out: list[CatalogEntry] = []
    for f in files:
        out.extend(parse_catalog_file(f))
    return out


def write_jsonl(entries: list[CatalogEntry], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for e in entries:
            fh.write(json.dumps(asdict(e), ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[CatalogEntry]:
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            d["persons"] = [Person(**p) for p in d["persons"]]
            out.append(CatalogEntry(**d))
    return out
