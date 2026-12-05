# Confirmatory run: how to run it on your own machine

Prepared 5 December 2026. Not yet run. What it tests and its pass/fail criteria are fixed in [archaism-index.md](archaism-index.md) ("The confirmatory run"); this file is only the how-to. It has to run on your machine because it needs CBDB, which the cloud environment cannot download.

Written for an Apple Silicon Mac with Homebrew. The KenLM build on macOS has not been tested from here (only on Linux), so step 2 has a fallback.

## Before you start

1. **Fresh authors.** `config/confirmatory.toml` adds 李翱 and 皇甫湜 as never-scored test authors (criterion 6′), as you decided on 5 December 2026. Do not look at their scores before the whole run has finished.
2. **Budget.** About 2 to 3 hours of mostly unattended time, around 15 GB of free disk, and as much RAM as you can spare (the masking indexes in step 8 are the memory peak; the cloud run used under 4 GB at k = 8 and builds one set per k). Keep the Mac plugged in, and stop it sleeping: run the script under `caffeinate -i`.

## Dry run in the cloud (5 December 2026)

To catch configuration errors before your run, the k = 8 build was run in the cloud with `config/confirmatory.toml` and variant table version 1, but without CBDB (so catalog dates and the old 618 cut-off): the test set builds, the fresh authors contribute 111 chunks in the five shared genres (李翱 77, 皇甫湜 34), the equal budget is 969,080 characters, and the leak check passes. No model was trained and nothing was scored.

## 1. Repository and Python

If you already have a checkout (for example in `~/ai-research/measuring-chinese-archaism`), `cd` into it and `git pull` instead of cloning.

```bash
git clone https://github.com/scartoon/measuring-chinese-archaism.git
cd measuring-chinese-archaism
brew install python@3.13 cmake boost zlib bzip2 xz eigen
python3.13 -m venv .venv && . .venv/bin/activate
pip install -e '.[test]'
pytest -q                       # should report all tests passed
```

## 2. KenLM (the language-model tool)

```bash
cd ..
git clone https://github.com/kpu/kenlm && cd kenlm
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j4 lmplz build_binary
export KENLM_BIN=$PWD/bin
cd ..
pip install cython && cython --cplus -3 python/kenlm.pyx -o python/kenlm.cpp && pip install .
python -c "import kenlm; print('kenlm ok')"
cd ../measuring-chinese-archaism
```

If `cmake` fails with an error about Boost's `system` component (recent Boost releases dropped that library), install an older Boost and point cmake at it: `brew install boost@1.85`, then rerun the cmake line with `-DCMAKE_PREFIX_PATH=$(brew --prefix boost@1.85)`. If that fails too, send me the last 30 lines of the error.

`KENLM_BIN` must be set in the same terminal you run the script from.

## 3. CBDB release

Already decided: the 30 May 2026 build, the last weekly build before the June standalone release, so nothing in it is newer than the CC BY-NC-SA data (pinned in [data-sources.md](data-sources.md) and [pipeline.md](pipeline.md) step 5 after your first CBDB run on 5 December). The script uses it by default and checks its SHA-256. If your checkout already has `data/cbdb/cbdb_20260530.zip` from that run, the download is skipped.

## 4. Run

```bash
caffeinate -i bash scripts/confirmatory_run.sh 2>&1 | tee confirm.log
```

The script stops at the first failure. Every step can be rerun: just run the same command again after fixing the cause. The steps, in order: tests; Kanripo metadata, catalog and all 9,342 texts at their pinned commits; cleaning; CBDB download, author linking and dating; masking indexes; training and test sets; leak check (must pass); KenLM training at k = 12, 8 and 6 plus the no_liu and full variants; sanity check (must pass, or nothing else runs); scoring; the 2 December dates and gaps; the archaism index.

Two places where it may stop and need a person (the CBDB link review from your 5 December run, including the overrides for 元禛 and 托克托, is already in `config/person_overrides.tsv`):

- **Ambiguous CBDB links.** `data/meta/dating_report.tsv` lists every text's date and flags. If a test or training author is flagged `ambiguous_cbdb`, add the right person to `config/person_overrides.tsv` and rerun. Send me the report if unsure.
- **Sanity check fails.** Stop there and send me `results/confirm/k8_main/sanity.tsv`. The rules say nothing else runs until it passes.

## 5. Send back the results

Everything under `results/confirm/` is numbers and titles only, no text. The verdict is in `results/confirm/index_summary.json` under `"criteria"`. Commit and push it to main:

```bash
git add results/confirm && git commit -m "Confirmatory run results" && git push
```

Two files in each folder are kept out of git by `.gitignore`, because their date column comes from CBDB and nothing derived from CBDB is committed: `sanity.tsv` and `index_ruler.tsv`. The pass/fail figures from them are in the summary files.
