"""Turn Kanripo "mandoku" text files into clean pieces.

A Kanripo text directory holds ``<KR_ID>_<NNN>.txt`` files, one per juan
(``_000`` is front matter: 四庫 提要, later prefaces). Lines end in ``¶``,
page breaks are ``<pb:...>``, interlinear commentary and collation notes are
in ASCII parentheses ``(...)`` with ``/`` marking the column split, and
uncoded characters are ``&KRnnnn;``.

What is removed, because it is not the author's language:
- the file header (``#`` lines), page and other ``<...>`` tags;
- everything in parentheses: interlinear commentary (e.g. 韓醇's notes in
  柳河東集, 朱熹's 考異 in the 昌黎 collection), variant readings, fanqie;
- Taisho apparatus lines (they contain ``＝`` and ``【...】``);
- front matter (四庫 提要, later prefaces, tables of contents) unless asked for.

Piece splitting. In 別集 and similar, headings are indented with full-width
spaces and body lines are not. (See classify_lines for how indented commentary is told
apart from titles.) A run of consecutive headings is read as:
genre section heading(s) (short, e.g. 書, 序, 碑誌), table-of-contents lines,
and finally the piece title, which is the last heading before body text.
Org-style ``*`` headings (Taisho, TLS texts) are headings too. This is a
heuristic: check ``archaism pieces-report`` output before relying on it.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .normalize import Normalizer

TAG_RE = re.compile(r"<[^<>]*>")
FILE_RE = re.compile(r"_(\d{3})\.txt$")
JUAN_TITLE_RE = re.compile(
    r"^(欽定四庫全書.*|.{0,24}[卷巻](之|第)?[一二三四五六七八九十百〇零]+.{0,16})$")
TLS_CHAPTER_RE = re.compile(r"^\d+(\.\d+)*\s*[《〈].*[》〉]\s*$")  # "1.1《五帝本紀》"
FILE_PROP_RE = re.compile(r"^#\+PROPERTY:\s*FILE\s+(.*)$")
JUAN_PROP_RE = re.compile(r"^#\+PROPERTY:\s*JUAN\s+(.*)$")
# Front matter: 四庫 提要, later prefaces, tables of contents. Juan 0 in SBCK
# files is front matter too. Single-juan texts keep 提要 and text in one file,
# so this is decided per JUAN/FILE block, not per file.
FRONT_JUAN_RE = re.compile(r"^(0|00|000|提要|序|原序|舊序|目録|目錄|總目|凡例)$")
FRONT_FILE_RE = re.compile(r"-(序|原序|目録|目錄|提要|凡例)\.?$")
# SBCK files concatenate several printed parts into one juan file and label
# each with a FILE property. Parts matching this pattern are not the author's
# main collection (appendices with other people's writing, tables of contents,
# collation notes) or are of weaker attribution (補遺, 外集), and are skipped
# unless the caller passes another pattern.
DEFAULT_EXCLUDE_PARTS = r"附錄|附録|目録|目錄|校文|校補|補刻|闕文|補遺|外集|遺文|考異|集傳|年譜|堂記"
MAX_HEADING_CHARS = 40
MAX_SECTION_CHARS = 4


@dataclass
class Piece:
    kr_id: str
    piece_no: int
    juan: int
    section: str      # collection's own genre heading, e.g. 書, 表狀
    title: str        # piece title (Han characters only, normalised)
    text: str         # normalised Han characters only
    toc: str = ""     # discarded heading lines, kept for inspection

    @property
    def piece_id(self) -> str:
        return f"{self.kr_id}:{self.juan:03d}:{self.piece_no:04d}"

    def to_json(self) -> str:
        d = asdict(self)
        d["piece_id"] = self.piece_id
        d["n_chars"] = len(self.text)
        return json.dumps(d, ensure_ascii=False)


class NoteStripper:
    """Removes parenthesised notes, which may in principle span lines.

    Also reports how many characters were inside notes, since double-column
    notes take half a cell each when estimating a line's printed width.
    """

    def __init__(self) -> None:
        self.depth = 0
        self.note_chars = 0

    def __call__(self, line: str) -> str:
        out = []
        self.note_chars = 0
        for ch in line:
            if ch == "(":
                self.depth += 1
            elif ch == ")":
                self.depth = max(0, self.depth - 1)
            elif self.depth == 0:
                out.append(ch)
            elif ch != "/":
                self.note_chars += 1
        return "".join(out)


@dataclass
class Line:
    kind: str          # skip | org | body
    content: str
    indent: int = 0    # leading full-width (or ASCII) spaces
    cells: int = 0     # estimated printed width: indent + main chars + notes/2


def read_line(raw: str, strip_notes: NoteStripper) -> Line:
    line = raw.rstrip("\n").replace("¶", "")
    if line.startswith("#"):
        return Line("skip", "")
    line = TAG_RE.sub("", line)
    if "＝" in line and "【" in line:
        return Line("skip", "")
    line = strip_notes(line)
    if not line.strip(" 　\t|"):
        return Line("skip", "")
    if line.startswith("*"):
        return Line("org", line.lstrip("*").strip())
    stripped = line.lstrip(" 　\t")
    indent = len(line) - len(stripped)
    content = stripped.strip(" 　\t|")
    cells = indent + len(content) + (strip_notes.note_chars + 1) // 2
    return Line("body", content, indent, cells)


def line_capacity(lines: list[Line]) -> int:
    """Printed line width of an edition (e.g. 21 cells in 四庫), estimated as
    the 90th percentile of the widths of unindented lines in the block (the
    widest line if there are fewer than five). Unindented lines never exceed
    the full width, so this errs low, which makes indented lines read as body."""
    widths = sorted(l.cells for l in lines if l.kind == "body" and l.indent == 0)
    if len(widths) < 5:
        return max((l.cells for l in lines if l.kind == "body"), default=0)
    return widths[int(0.9 * (len(widths) - 1))]


def classify_lines(lines: list[Line], org_only: bool) -> list[tuple[str, str]]:
    """Decide heading or body for each line of one file.

    Kanripo transcribes the printed page line by line. Body text starts at the
    top of the column; titles are indented. But commentary and some prose are
    indented too (水經注's 注, 洛陽伽藍記, 非國語's quoted 國語 passages), so:
    - org ``*`` lines and TLS chapter lines are headings;
    - in ``org_only`` texts (Taisho, TLS) everything else is body;
    - an indented line is a heading only if it does not fill the printed
      line and does not continue a full indented line above it; lines with a
      one-character indent are headings only before the file's first body
      line (juan titles, tables of contents);
    - a non-indented line before the first body line that looks like a juan
      title (柳河東集卷一, 欽定四庫全書) is a heading.
    """
    cap = line_capacity(lines)
    out: list[tuple[str, str]] = []
    seen_body = False
    prev_full_indented = False
    for l in lines:
        if l.kind == "skip":
            continue
        if l.kind == "org" or TLS_CHAPTER_RE.match(l.content):
            out.append(("heading", l.content))
            prev_full_indented = False
            continue
        if org_only:
            out.append(("body", l.content))
            seen_body = True
            continue
        full = cap > 0 and l.cells >= cap - 1
        is_heading = False
        if l.indent > 0 and len(l.content) <= MAX_HEADING_CHARS and not prev_full_indented:
            if not full and (l.indent >= 2 or not seen_body):
                is_heading = True
        elif l.indent == 0 and not seen_body and JUAN_TITLE_RE.match(l.content):
            is_heading = True
        if is_heading:
            out.append(("heading", l.content))
            prev_full_indented = False
        else:
            out.append(("body", l.content))
            seen_body = True
            prev_full_indented = l.indent > 0 and full
    return out


def juan_files(text_dir: Path) -> list[tuple[int, Path]]:
    out = []
    for f in sorted(text_dir.glob("*.txt")):
        if f.name.startswith(".") or not f.is_file():   # editor lock files in some repos
            continue
        m = FILE_RE.search(f.name)
        if m:
            out.append((int(m.group(1)), f))
    return out


def parse_juan_range(spec: str | None) -> set[int] | None:
    """'1-40,45' -> {1..40, 45}; None or '' -> None (all)."""
    if not spec:
        return None
    keep: set[int] = set()
    for part in str(spec).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            keep.update(range(int(a), int(b) + 1))
        elif part:
            keep.add(int(part))
    return keep


def detect_org_headings(files: list[tuple[int, Path]]) -> bool:
    """True if the text marks headings with org ``*`` lines (Taisho, TLS)."""
    for _, f in files[:3]:
        head = f.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\*+ ", head, re.M):
            return True
    return False


def _blocks(path: Path):
    """Split one file into blocks at JUAN / FILE property lines.

    Yields (juan_label, file_label, raw_lines)."""
    juan_label, file_label, buf = "", "", []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        jm = JUAN_PROP_RE.match(raw)
        fm = FILE_PROP_RE.match(raw)
        if jm or fm:
            if buf:
                yield juan_label, file_label, buf
                buf = []
            if jm:
                juan_label = jm.group(1).strip()
            if fm:
                file_label = re.sub(r"^SB\w+?-\d+", "", fm.group(1)).strip()
            continue
        buf.append(raw)
    if buf:
        yield juan_label, file_label, buf


def split_pieces(kr_id: str, text_dir: Path, norm: Normalizer, *,
                 juan: str | None = None, include_front_matter: bool = False,
                 heading_mode: str = "auto",
                 exclude_parts: str | None = DEFAULT_EXCLUDE_PARTS) -> list[Piece]:
    keep = parse_juan_range(juan)
    files = juan_files(text_dir)
    org_only = detect_org_headings(files) if heading_mode == "auto" else heading_mode == "org"
    skip_re = re.compile(exclude_parts) if exclude_parts else None
    pieces: list[Piece] = []
    section = ""
    pending: list[str] = []        # heading run not yet followed by body
    cur: Piece | None = None
    body: list[str] = []

    def close() -> None:
        nonlocal cur, body
        if cur is not None:
            cur.text = norm("".join(body))
            if cur.text:
                pieces.append(cur)
        cur, body = None, []

    for j, path in files:
        if keep is not None and j not in keep:
            continue
        for juan_label, file_label, raw_lines in _blocks(path):
            # SBCK blocks carry a FILE label naming the printed part, which is
            # more reliable than the JUAN number (顔氏家訓 puts its whole text
            # under JUAN 0); other witnesses only have the JUAN label.
            if file_label:
                front = bool(FRONT_FILE_RE.search(file_label))
            else:
                front = bool(FRONT_JUAN_RE.match(juan_label))
            excluded = bool(skip_re and (skip_re.search(file_label) or skip_re.search(juan_label)))
            if (front and not include_front_matter) or excluded:
                close()
                pending = []
                continue
            strip_notes = NoteStripper()
            lines = [read_line(r, strip_notes) for r in raw_lines]
            for kind, content in classify_lines(lines, org_only):
                if kind == "heading":
                    pending.append(content)
                    continue
                if pending:
                    close()
                    heads = [h for h in (norm(x) for x in pending) if h]
                    title, toc = (heads[-1], " / ".join(heads[:-1])) if heads else ("", "")
                    secs = [h for h in heads[:-1] if len(h) <= MAX_SECTION_CHARS]
                    if secs:
                        section = secs[-1]
                    cur = Piece(kr_id=kr_id, piece_no=len(pieces) + 1, juan=j,
                                section=section, title=title, text="", toc=toc)
                    pending = []
                elif cur is None:
                    cur = Piece(kr_id=kr_id, piece_no=len(pieces) + 1, juan=j,
                                section=section, title="", text="")
                body.append(content)
    close()
    for i, p in enumerate(pieces, 1):
        p.piece_no = i
    return pieces


def write_pieces(pieces: list[Piece], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for p in pieces:
            fh.write(p.to_json() + "\n")


def read_pieces(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]
