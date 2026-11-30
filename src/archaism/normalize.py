"""Character normalisation (counting rule 2 in docs/data-sources.md).

Order of operations, applied to every text the same way:

1. Kanripo gaiji codes such as ``&KR0058;`` are replaced by the normalised
   character from the KR-Gaiji list, or by a private-use character that is
   unique per code when no normalised form exists (so it still counts as one
   character and still matches itself in n-gram checks).
2. CJK compatibility ideographs are folded to their unified forms.
3. The versioned variant table ``config/variants.tsv`` maps glyph variants to
   one standard form (旣→既, 爲→為, 巻→卷 ...). Edition orthography would
   otherwise look like a date signal: most Han anchors come from 四庫 while the
   Tang test texts come from 四部叢刊, and their glyph habits differ.
4. Merge classes in ``config/merge_classes.tsv`` (Qing taboo substitutions
   such as 玄/元) collapse each class to one token, in all texts alike.
5. Everything that is not a CJK ideograph is dropped: punctuation (most
   Kanripo witnesses are unpunctuated, so punctuated ones are made to match),
   Latin letters, digits, spaces.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

GAIJI_RE = re.compile(r"&(KR\d{4,5});")
PUA_BASE = 0xF0000  # Supplementary Private Use Area-A, far from real text


def is_han(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x3400 <= cp <= 0x4DBF or 0x4E00 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF
        or 0x20000 <= cp <= 0x323AF or cp == 0x3007  # 〇
        or PUA_BASE <= cp <= PUA_BASE + 0xFFFD
    )


def load_gaiji(path: Path | None) -> dict[str, str]:
    """KR-Gaiji charlist.org.txt: KRnnnn TAB count TAB unicode/IDS TAB normalised TAB image."""
    table: dict[str, str] = {}
    if path is None or not path.exists():
        return table
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) < 4 or not parts[0].startswith("KR"):
            continue
        code, uni, norm = parts[0], parts[2].strip(), parts[3].strip()
        for cand in (norm, uni):
            if len(cand) == 1 and is_han(cand):
                table[code] = cand
                break
    return table


def gaiji_placeholder(code: str) -> str:
    return chr(PUA_BASE + int(code[2:]))


def load_pairs(path: Path) -> dict[str, str]:
    """Two-column TSV (variant, standard); lines starting with # are comments."""
    out: dict[str, str] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as fh:
        for row in csv.reader(fh, delimiter="\t"):
            if not row or row[0].startswith("#") or len(row) < 2:
                continue
            src, dst = row[0].strip(), row[1].strip()
            if len(src) == 1 and len(dst) == 1 and src != dst:
                out[src] = dst
    return out


def load_merge_classes(path: Path) -> dict[str, str]:
    """TSV: class_id, characters (all collapsed to the first one), enabled (yes/no), note."""
    out: dict[str, str] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as fh:
        for row in csv.reader(fh, delimiter="\t"):
            if not row or row[0].startswith("#") or len(row) < 3:
                continue
            chars, enabled = row[1].strip(), row[2].strip().lower()
            if enabled != "yes" or len(chars) < 2:
                continue
            for c in chars[1:]:
                out[c] = chars[0]
    return out


class Normalizer:
    def __init__(self, config_dir: Path, gaiji_path: Path | None = None):
        self.gaiji = load_gaiji(gaiji_path)
        self.variants = load_pairs(config_dir / "variants.tsv")
        self.merge = load_merge_classes(config_dir / "merge_classes.tsv")
        table = {}
        for src, dst in self.variants.items():
            table[ord(src)] = self.merge.get(dst, dst)
        for src, dst in self.merge.items():
            table.setdefault(ord(src), dst)
        self._table = table

    def replace_gaiji(self, text: str) -> str:
        return GAIJI_RE.sub(lambda m: self.gaiji.get(m.group(1)) or gaiji_placeholder(m.group(1)), text)

    def char(self, ch: str) -> str:
        if 0xF900 <= ord(ch) <= 0xFAFF:
            ch = unicodedata.normalize("NFKC", ch)
        return ch.translate(self._table)

    def char_string(self, text: str) -> str:
        """Map each character (variants, merge classes) without dropping anything."""
        return "".join(self.char(c) for c in text)

    def __call__(self, text: str) -> str:
        """Full normalisation: gaiji, folding, variants, merge classes, keep Han only."""
        text = self.replace_gaiji(text)
        out = []
        for ch in text:
            if not is_han(ch):
                continue
            out.append(self.char(ch))
        return "".join(out)


@lru_cache(maxsize=4)
def default_normalizer(config_dir: str, gaiji_path: str | None) -> Normalizer:
    return Normalizer(Path(config_dir), Path(gaiji_path) if gaiji_path else None)
