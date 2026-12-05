# Confirmatory run: how to run it on your own machine

Prepared 5 December 2026. Not yet run. What it tests and its pass/fail criteria are fixed in [archaism-index.md](archaism-index.md) ("The confirmatory run"); this file is only the how-to. It has to run on your machine because it needs CBDB, which the cloud environment cannot download.

Written for an Apple Silicon Mac with Homebrew. The KenLM build on macOS has not been tested from here (only on Linux), so step 2 has a fallback.

## Before you start

1. **Fresh authors.** `config/confirmatory.toml` adds 李翱 and 皇甫湜 as never-scored test authors (criterion 6′), as you decided on 5 December 2026. Do not look at their scores before the whole run has finished.
2. **Budget.** About 2 to 3 hours of mostly unattended time, around 15 GB of free disk, and as much RAM as you can spare (the masking indexes in step 8 are the memory peak; the cloud run used under 4 GB at k = 8 and builds one set per k). Keep the Mac plugged in, and stop it sleeping: run the script under `caffeinate -i`.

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

## 3. Choose the CBDB release

The licence matters here (see [pipeline.md](pipeline.md), "CBDB licence"): since 20 August 2026, CBDB data newer than the current standalone academic release is under stricter terms than CC BY-NC-SA. So use the standalone release itself, BJ 20260602, the one recorded in [data-sources.md](data-sources.md).

- **Preferred:** download it by hand from the CBDB site's "Download CBDB Standalone Database" page (cbdb.hsites.harvard.edu). If it is a `.zip` holding a `.sqlite3`/`.db` file, put the zip in `data/cbdb/` and set `CBDB_URL` to any URL ending in the same file name, for example `export CBDB_URL=https://local/CBDB_20260602.zip` if the file is `data/cbdb/CBDB_20260602.zip`: the download is skipped when the file is already there. If it is a `.7z` or another format, unpack it, zip the `.sqlite3` file on its own (`zip CBDB_20260602.zip <file>.sqlite3`) and do the same.
- **Fallback:** the nearest build on Hugging Face is from 6 June 2026 (listed on 5 December 2026 in the `history/cbdb_202606` folder of huggingface.co/datasets/cbdb/cbdb-sqlite). It is four days newer than the standalone release, so check the CBDB licensing page first: `export CBDB_URL=https://huggingface.co/datasets/cbdb/cbdb-sqlite/resolve/main/history/cbdb_202606/cbdb_20260606.zip`

After the run, `data/cbdb/RELEASE.json` records what was used; send me the file name and its SHA-256 (`shasum -a 256 data/cbdb/*.zip`) and I will record them in data-sources.md.

## 4. Run

```bash
caffeinate -i bash scripts/confirmatory_run.sh 2>&1 | tee confirm.log
```

The script stops at the first failure. Every step can be rerun: just run the same command again after fixing the cause. The steps, in order: tests; Kanripo metadata, catalog and all 9,342 texts at their pinned commits; cleaning; CBDB download, author linking and dating; masking indexes; training and test sets; leak check (must pass); KenLM training at k = 12, 8 and 6 plus the no_liu and full variants; sanity check (must pass, or nothing else runs); scoring; the 2 December dates and gaps; the archaism index.

Two places where it may stop and need a person:

- **Ambiguous CBDB links.** `data/meta/dating_report.tsv` lists every text's date and flags. If a test or training author is flagged `ambiguous_cbdb`, add the right person to `config/person_overrides.tsv` and rerun. Send me the report if unsure.
- **Sanity check fails.** Stop there and send me `results/confirm/k8_main/sanity.tsv`. The rules say nothing else runs until it passes.

## 5. Send back the results

Everything under `results/confirm/` is numbers and titles only, no text. The verdict is in `results/confirm/index_summary.json` under `"criteria"`. Commit and push it to main:

```bash
git add results/confirm && git commit -m "Confirmatory run results" && git push
```

Two files in each folder are kept out of git by `.gitignore`, because their date column comes from CBDB and nothing derived from CBDB is committed: `sanity.tsv` and `index_ruler.tsv`. The pass/fail figures from them are in the summary files.
