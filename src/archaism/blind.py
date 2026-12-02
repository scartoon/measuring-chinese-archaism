"""Draw the blind pairwise test (pilot-plan.md, "The blind pairwise test").

The pairs are drawn by a fixed rule and a fixed random seed, *before any era
model is trained*, so the choice cannot be shaped by results. Simon decided on
2 December 2026 that Claude, not Dar, picks the pairs; because the person
picking also runs the models, the rule below is mechanical and written down
first, and the pairs file and answer key are committed only as SHA-256
hashes (the pairs file names the pieces, so it would reveal the key).

Rule (version 1, 2 December 2026):

1. Passages are 300-character chunks from ``data/pilot/k8/test.jsonl``: test
   targets only, one of the five shared genres, at least 300 unmasked
   characters, and no self-naming that would give the author away (宗元,
   子厚, 退之, 韓愈, 居易, 樂天, 微之, 元稹, 德輿, 陸贄 ...).
2. Archaizer side: 韓愈 or 柳宗元. Other side: 陸贄 or 權德輿 (parallel
   prose) or 白居易 or 元稹 (plain style); all within about 30 years.
   獨孤及 (a precursor) and 李商隱 (too late) are left out.
3. "Famous" pieces are those whose title appears in one of three teaching
   anthologies in Kanripo: 呂祖謙《古文關鍵》 (KR4h0041), 樓昉《崇古文訣》
   (KR4h0044) or 《御選古文淵鑒》 (KR4h0138). (《古文觀止》 is not in
   Kanripo, so these stand in for it.) "Obscure" pieces are in none of them
   and not in 茅坤《唐宋八大家文鈔》 (KR4h0115) either. Famous pairs have a
   famous archaizer passage; obscure pairs have obscure passages on both sides.
4. Up to 15 famous and 15 obscure pairs. The 2 December draw gave 11
   famous and 15 obscure (26 pairs): the famous pool runs out once self-naming
   chunks are excluded. Pass bar for 26 pairs: 18 correct (chance 3.8%). Genres are
   cycled 書, 序, 記, 碑誌, 表狀 within each stratum; when a genre has no
   candidates the next one is used. One passage per piece; a random chunk of
   each piece; sides A and B in random order. Seed 20261202.

Passages are recorded by piece id and character offsets in the cleaned,
normalised piece text, with a SHA-256 of the passage text, so that no corpus
text is committed and any later change to cleaning is detected.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

ARCHAIZERS = {"韓愈", "柳宗元"}
OTHERS = {"陸贄", "權德輿", "白居易", "元稹"}
GENRES = ["書", "序", "記", "碑誌", "表狀"]
FAMOUS_ANTHOLOGIES = ["KR4h0041", "KR4h0044", "KR4h0138"]
BROAD_ANTHOLOGY = "KR4h0115"
SELF_NAMES = ["宗元", "子厚", "退之", "韓愈", "韓吏部", "居易", "樂天", "微之", "元稹",
              "德輿", "載之", "陸贄", "敬輿", "柳州", "昌黎"]
SEED = 20261202
N_PER_STRATUM = 15
RULE_VERSION = "1 (2026-12-02)"


def anthology_titles(data: Path, ids: list[str]) -> set[str]:
    titles = set()
    for kid in ids:
        with (data / "clean" / f"{kid}.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                t = json.loads(line)["title"]
                if len(t) >= 4:
                    titles.add(t)
    return titles


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def draw_pairs(data: Path, k: int = 8, log=print) -> tuple[list[dict], list[str]]:
    famous_t = anthology_titles(data, FAMOUS_ANTHOLOGIES)
    broad_t = anthology_titles(data, [BROAD_ANTHOLOGY])

    def status(title: str) -> str:
        if title in famous_t:
            return "famous"
        if title in broad_t:
            return "anthologised"
        return "obscure"

    by_piece: dict[str, list[dict]] = defaultdict(list)
    with (data / "pilot" / f"k{k}" / "test.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r["role"] != "target" or r["genre_group"] not in GENRES:
                continue
            if r["author"] not in ARCHAIZERS | OTHERS or r["n_unmasked"] < 300:
                continue
            if any(n in r["text"] for n in SELF_NAMES):
                continue
            r["fame"] = status(r["title"])
            by_piece[r["piece_id"]].append(r)

    rng = random.Random(SEED)
    # pools[(side, fame, genre)] -> list of piece ids
    pools: dict[tuple, list[str]] = defaultdict(list)
    for pid in sorted(by_piece):
        r = by_piece[pid][0]
        side = "arch" if r["author"] in ARCHAIZERS else "other"
        pools[(side, r["fame"], r["genre_group"])].append(pid)
    for key in pools:
        rng.shuffle(pools[key])

    used: set[str] = set()

    def take(side: str, fame: str, genre: str) -> dict | None:
        for pid in pools.get((side, fame, genre), []):
            if pid not in used:
                used.add(pid)
                return rng.choice(by_piece[pid])
        return None

    pairs, key_lines = [], []
    for stratum in ("famous", "obscure"):
        other_fame = ["obscure"] if stratum == "obscure" else ["famous", "anthologised", "obscure"]
        gi = 0
        made = 0
        tries = 0
        while made < N_PER_STRATUM and tries < 10 * N_PER_STRATUM:
            tries += 1
            genre = GENRES[gi % len(GENRES)]
            gi += 1
            have_arch = any(p not in used for p in pools.get(("arch", stratum, genre), []))
            have_other = any(p not in used for f in other_fame for p in pools.get(("other", f, genre), []))
            if not (have_arch and have_other):
                continue
            a = take("arch", stratum, genre)
            b = None
            for f in rng.sample(other_fame, len(other_fame)):
                b = take("other", f, genre)
                if b:
                    break
            made += 1
            n = len(pairs) + 1
            sides = [a, b]
            rng.shuffle(sides)
            rec = {"pair": n, "stratum": stratum, "genre": genre}
            for label, s in zip("AB", sides):
                rec[f"{label}_piece_id"] = s["piece_id"]
                rec[f"{label}_chunk"] = s["chunk"]
                rec[f"{label}_n_chars"] = len(s["text"])
                rec[f"{label}_sha256"] = sha(s["text"])
                rec[f"_{label}"] = s
            pairs.append(rec)
            arch_label = "A" if sides[0]["author"] in ARCHAIZERS else "B"
            key_lines.append(f"{n}\t{arch_label}\t{sides[0]['author']}\t{sides[1]['author']}")
        if made < N_PER_STRATUM:
            log(f"WARNING: only {made} {stratum} pairs could be drawn")
    return pairs, key_lines


def write_outputs(pairs: list[dict], key_lines: list[str], repo: Path, data: Path, log=print) -> None:
    out_dir = data / "pilot" / "blind"
    out_dir.mkdir(parents=True, exist_ok=True)
    key_text = "pair\tarchaizer\tauthor_A\tauthor_B\n" + "\n".join(key_lines) + "\n"
    (out_dir / "answer_key.txt").write_text(key_text, encoding="utf-8")
    # readable passages for a human reader: no titles, no authors
    with (out_dir / "passages.txt").open("w", encoding="utf-8") as fh:
        for p in pairs:
            fh.write(f"=== Pair {p['pair']} ({p['genre']})\n")
            for label in "AB":
                fh.write(f"--- {label}\n{p['_' + label]['text']}\n")
            fh.write("\n")
    cols = ["pair", "stratum", "genre"] + [f"{s}_{c}" for s in "AB"
                                           for c in ("piece_id", "chunk", "n_chars", "sha256")]
    # The pairs file names the pieces, so it reveals the key; it is kept out
    # of the (public) repository like the key itself. Only SHA-256 hashes of
    # both files are committed, which fixes the pairs and the key before
    # scoring without disclosing them.
    pairs_path = out_dir / "blind_pairs.tsv"
    with pairs_path.open("w", encoding="utf-8") as fh:
        fh.write(f"# Blind pairwise test, rule version {RULE_VERSION}, seed {SEED}; see src/archaism/blind.py\n")
        fh.write("\t".join(cols) + "\n")
        for p in pairs:
            fh.write("\t".join(str(p[c]) for c in cols) + "\n")
    pdir = repo / "pilot"
    pdir.mkdir(exist_ok=True)
    lines = []
    for f in (pairs_path, out_dir / "answer_key.txt"):
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}")
    (pdir / "blind_test.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"{len(pairs)} pairs; hashes -> {pdir / 'blind_test.sha256'}")
    log(f"pairs, answer key and readable passages (not committed) -> {out_dir}")
