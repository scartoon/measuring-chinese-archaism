#!/usr/bin/env bash
# Confirmatory run (docs/confirmatory-run.md). Run from the repository root
# with the virtual environment active and KENLM_BIN set:
#
#   caffeinate -i bash scripts/confirmatory_run.sh 2>&1 | tee confirm.log
#
# Every step is resumable: if one fails, fix the cause and run the script
# again; finished downloads and up-to-date models are not redone.
set -euo pipefail

CFG=config/confirmatory.toml
OUT=results/confirm
A="archaism --config $CFG --results $OUT"
# Pinned CBDB release (docs/data-sources.md): the 30 May 2026 build.
CBDB_URL="${CBDB_URL:-https://huggingface.co/datasets/cbdb/cbdb-sqlite/resolve/main/history/cbdb_202605/cbdb_20260530.zip}"
CBDB_SHA256="${CBDB_SHA256:-0bffe3bf07b373c277fab4c47bced23e71613f1abea19d6c9f6a76474f2b909e}"
: "${KENLM_BIN:?set KENLM_BIN to kenlm/build/bin (see docs/pipeline.md, KenLM)}"
WORKERS="${WORKERS:-4}"

step() { printf '\n=== %s  %s\n' "$(date '+%H:%M:%S')" "$*"; }

step "0. tests";                     pytest -q
step "1. Kanripo metadata";          $A fetch-meta --pinned
step "2. catalog";                   $A catalog
step "3. all Kanripo texts (~40 min, ~3.5 GB)"; $A fetch --all --pinned --workers 16
step "4. clean";                     $A clean --all --workers "$WORKERS"
step "5. CBDB";                      $A cbdb-download --url "$CBDB_URL" ${CBDB_SHA256:+--sha256 "$CBDB_SHA256"}
step "6. link authors to CBDB";      $A link-cbdb
step "7. dates";                     $A dates
step "8. masking indexes";           $A pilot-index
step "9. training and test sets";    $A pilot-build
                                     $A pilot-build --k 8 --variant no_liu full
step "10. leak check";               $A leak-check
step "11. train models";             $A train-lms --workers "$WORKERS"
                                     $A train-lms --k 8 --variant no_liu full --workers "$WORKERS"
step "12. sanity check (must pass)"; $A score --k 8 --subset sanity --workers "$WORKERS"
                                     $A sanity
step "13. score everything";         $A score --workers "$WORKERS"
                                     $A score --k 8 --variant no_liu full --workers "$WORKERS"
step "14. dates and gaps (2 Dec rules)"; $A results
                                     $A results --k 8 --variant no_liu full
step "15. archaism index (5 Dec rules)"; $A index
step "done: results in $OUT/, verdict in $OUT/index_summary.json"
