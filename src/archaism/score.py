"""Era language models and scoring (pilot-plan.md steps 2, 4 and 5).

Everything in this module was written, and its rules fixed, on 2 December 2026
before any era model was trained. The rules are listed in pilot-plan.md under
"Scoring rules fixed before scoring"; the short version:

* Models. One character 5-gram model per era, seed, channel and masking
  length k, trained with KenLM's ``lmplz`` (modified Kneser-Ney, default
  settings, ``--discount_fallback``) on ``data/pilot/k{k}/eras*/<era>/seed{s}.txt``.
* Channels. ``full``: the text as it is. ``function``: every character not
  in ``config/function_words.txt`` becomes the placeholder ``X``. ``content``:
  every function word becomes the placeholder ``F``. The same transformation
  is applied to training and test text.
* Surprisal. Each unmasked stretch of a chunk is scored as its own sentence
  (start-of-sentence context, no end-of-sentence token), the same way the
  training lines were cut. Surprisal is in bits. A chunk's surprisal under an
  era is the mean over that era's seeds of the summed surprisal of its
  unmasked characters.
* Linguistic date. With no prior preference between eras, era weights are
  proportional to 2^(-S_e) (Bayes' rule) and the chunk's date is the
  weighted mean of the representative years. A piece's date is the median
  of its chunk dates (the piece mean is reported as a secondary figure).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CHANNELS = ("full", "function", "content")
FUNC_PLACEHOLDER = "X"
CONTENT_PLACEHOLDER = "F"
ORDER = 5
BITS_PER_LOG10 = math.log2(10)


# ---------------------------------------------------------------------------
# Function words and channels

def load_function_words(path: Path, norm=None) -> set[str]:
    words = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        ch = line.split("\t")[0].strip()
        if norm is not None:
            ch = norm.char(ch)
        if ch:
            words.add(ch)
    return words


def transform(chars: str, channel: str, fw: set[str]) -> list[str]:
    if channel == "full":
        return list(chars)
    if channel == "function":
        return [c if c in fw else FUNC_PLACEHOLDER for c in chars]
    if channel == "content":
        return [CONTENT_PLACEHOLDER if c in fw else c for c in chars]
    raise ValueError(channel)


# ---------------------------------------------------------------------------
# Training

def kenlm_bin() -> Path:
    """Directory holding lmplz and build_binary: $KENLM_BIN, else PATH."""
    env = os.environ.get("KENLM_BIN")
    if env:
        return Path(env)
    found = shutil.which("lmplz")
    if found:
        return Path(found).parent
    raise FileNotFoundError("lmplz not found: build KenLM and set KENLM_BIN to its build/bin directory "
                            "(see docs/pipeline.md, 'Scoring')")


def model_root(data: Path, k: int, variant: str = "main") -> Path:
    return data / "models" / f"k{k}" / variant


@dataclass
class TrainJob:
    src: str          # training text, one segment per line, characters space-separated
    out: str          # .klm path
    channel: str
    fw: frozenset
    bin_dir: str
    memory: str = "1G"


def _train_one(job: TrainJob) -> str:
    out = Path(job.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    bin_dir = Path(job.bin_dir)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        txt = Path(tmp) / "train.txt"
        with open(job.src, encoding="utf-8") as fi, txt.open("w", encoding="utf-8") as fo:
            for line in fi:
                chars = line.strip().replace(" ", "")
                if chars:
                    fo.write(" ".join(transform(chars, job.channel, job.fw)) + "\n")
        arpa = Path(tmp) / "model.arpa"
        with txt.open("rb") as fi, arpa.open("wb") as fo:
            r = subprocess.run([str(bin_dir / "lmplz"), "-o", str(ORDER), "--discount_fallback",
                                "-S", job.memory, "-T", tmp], stdin=fi, stdout=fo,
                               stderr=subprocess.PIPE)
        if r.returncode:
            raise RuntimeError(f"lmplz failed on {job.src} ({job.channel}): {r.stderr.decode()[-2000:]}")
        r = subprocess.run([str(bin_dir / "build_binary"), str(arpa), str(out)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode:
            raise RuntimeError(f"build_binary failed: {r.stderr.decode()[-2000:]}")
    return str(out)


def train_models(data: Path, k: int, fw: set[str], variant: str = "main",
                 channels=CHANNELS, workers: int = 4, log=print) -> list[Path]:
    from .pilot import eras_dir
    src_root = eras_dir(data, k, variant)
    jobs = []
    for src in sorted(src_root.glob("*/seed*.txt")):
        era, seed = src.parent.name, src.stem
        for ch in channels:
            out = model_root(data, k, variant) / era / f"{seed}.{ch}.klm"
            if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
                continue
            jobs.append(TrainJob(str(src), str(out), ch, frozenset(fw), str(kenlm_bin())))
    if not jobs:
        log(f"k={k} {variant}: all models up to date")
    with ProcessPoolExecutor(workers) as ex:
        for done in ex.map(_train_one, jobs):
            log(f"trained {done}")
    return sorted(model_root(data, k, variant).glob("*/*.klm"))


# ---------------------------------------------------------------------------
# Scoring

def unmasked_spans(n: int, masked: list[list[int]]) -> list[tuple[int, int]]:
    mask = np.zeros(n, dtype=bool)
    for a, b in masked:
        mask[a:b] = True
    spans, start = [], None
    for i, flag in enumerate(mask.tolist() + [True]):
        if not flag and start is None:
            start = i
        elif flag and start is not None:
            spans.append((start, i))
            start = None
    return spans


def char_surprisal(model, text: str, masked: list[list[int]], channel: str, fw: set[str]) -> np.ndarray:
    """Per-character surprisal in bits; NaN at masked positions."""
    out = np.full(len(text), np.nan)
    for a, b in unmasked_spans(len(text), masked):
        toks = transform(text[a:b], channel, fw)
        scores = [s[0] for s in model.full_scores(" ".join(toks), bos=True, eos=False)]
        out[a:b] = -np.asarray(scores) * BITS_PER_LOG10
    return out


def read_test(data: Path, k: int) -> list[dict]:
    with (data / "pilot" / f"k{k}" / "test.jsonl").open(encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def _score_model(args) -> tuple[str, np.ndarray]:
    import kenlm
    path, test_path, channel, fw = args
    model = kenlm.Model(path)
    sums = []
    with open(test_path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            s = char_surprisal(model, r["text"], r["masked"], channel, fw)
            sums.append(float(np.nansum(s)))
    return path, np.asarray(sums)


def score_all(data: Path, k: int, eras: list[str], fw: set[str], variant: str = "main",
              test_k: int | None = None, subset: str = "all", workers: int = 4, log=print) -> Path:
    """Summed surprisal of every test chunk under every model.

    Writes ``data/scores/k{k}/{variant}/surprisal_{subset}.npz`` holding an array
    ``S[chunk, era, seed, channel]`` (bits) and the chunk keys. ``subset =
    "sanity"`` scores only the held-out sanity texts, so that the sanity check
    can run before any target passage is scored (pilot-plan.md step 2).
    """
    test_k = test_k or k
    recs = read_test(data, test_k)
    out = data / "scores" / f"k{k}" / variant
    out.mkdir(parents=True, exist_ok=True)
    if subset == "sanity":
        recs = [r for r in recs if r["role"] == "sanity"]
    test_path = out / f"chunks_{subset}.jsonl"
    with test_path.open("w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    root = model_root(data, k, variant)
    seeds = sorted({p.name.split(".")[0] for p in root.glob("*/seed*.klm")})
    S = np.full((len(recs), len(eras), len(seeds), len(CHANNELS)), np.nan)
    jobs = []
    for ei, era in enumerate(eras):
        for si, seed in enumerate(seeds):
            for ci, ch in enumerate(CHANNELS):
                p = root / era / f"{seed}.{ch}.klm"
                if not p.exists():
                    raise FileNotFoundError(f"missing model {p}: run archaism train-lms")
                jobs.append(((ei, si, ci), (str(p), str(test_path), ch, frozenset(fw))))
    with ProcessPoolExecutor(workers) as ex:
        for (idx, _), (path, sums) in zip(jobs, ex.map(_score_model, [j[1] for j in jobs])):
            S[:, idx[0], idx[1], idx[2]] = sums
            log(f"scored {path}")
    np.savez_compressed(out / f"surprisal_{subset}.npz", S=S, eras=np.array(eras), seeds=np.array(seeds),
                        channels=np.array(CHANNELS),
                        piece_id=np.array([r["piece_id"] for r in recs]),
                        chunk=np.array([r["chunk"] for r in recs]),
                        n_unmasked=np.array([r["n_unmasked"] for r in recs]))
    return out / f"surprisal_{subset}.npz"


# ---------------------------------------------------------------------------
# Dates

def era_weights(S: np.ndarray) -> np.ndarray:
    """Bayes weights from summed surprisal in bits, last axis = eras."""
    x = -S * math.log(2)
    x = x - np.nanmax(x, axis=-1, keepdims=True)
    w = np.exp(x)
    return w / w.sum(axis=-1, keepdims=True)


def linguistic_dates(S_chunk_era: np.ndarray, years: np.ndarray) -> np.ndarray:
    """S_chunk_era[chunk, era] summed surprisal (bits) -> date per chunk."""
    return era_weights(S_chunk_era) @ years
