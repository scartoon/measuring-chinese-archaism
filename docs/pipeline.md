# Corpus pipeline: how to run it and what each step does

Status: built and tested 30 November 2026 (code in `src/archaism/`, configuration in `config/`). Corpus texts are never committed; everything downloaded or derived goes into the git-ignored `data/` folder. What *is* committed is the information needed to rebuild exactly the same corpus: [`manifests/kanripo_editions.tsv`](../manifests/kanripo_editions.tsv) (which witness and which git commit of every Kanripo text) and [`manifests/kanripo_meta.tsv`](../manifests/kanripo_meta.tsv) (the catalog and gaiji list commits).

## Setup

Python 3.11 or later, git, and numpy.

```bash
git clone https://github.com/scartoon/measuring-chinese-archaism.git
cd measuring-chinese-archaism
python -m venv .venv && . .venv/bin/activate
pip install -e '.[test]'
pytest -q                      # 19 tests, under a second, no network needed
```

## The full run

| Step | Command | What it does | Time and space (estimates) |
|---|---|---|---|
| 1 | `archaism fetch-meta --pinned` | Fetch KR-Catalog and KR-Gaiji at the commits in `manifests/kanripo_meta.tsv` | Seconds, 20 MB |
| 2 | `archaism catalog` | Parse the catalog into `data/meta/catalog.jsonl` (10,148 texts) | Seconds |
| 3 | `archaism fetch --all --pinned --workers 16` | Fetch every Kanripo text at the pinned commit. Resumable: rerun after a network failure and it continues. Without `--pinned` it takes the current head of the preferred witness and updates the manifest | About 30 minutes, several GB (see the trial run below) |
| 4 | `archaism clean --all --workers 8` | Strip notes and markup, normalise characters, split into pieces: `data/clean/<KR_ID>.jsonl` | Minutes, CPU-bound |
| 5 | `archaism cbdb-download --url https://huggingface.co/datasets/cbdb/cbdb-sqlite/resolve/main/history/cbdb_202605/cbdb_20260530.zip --sha256 0bffe3bf07b373c277fab4c47bced23e71613f1abea19d6c9f6a76474f2b909e` (the pinned release, see data-sources.md) | CBDB SQLite. Read the licence note below before choosing the release | Minutes, about 1 GB |
| 6 | `archaism link-cbdb` (needs steps 1 and 2 first) | Link every catalog author and translator to CBDB: `data/meta/cbdb_links.jsonl` | 2 minutes |
| 7 | `archaism dates` | Date range, tier and flags for every text: `data/meta/text_dates.jsonl` and a readable `dating_report.tsv` | Seconds |
| 8 | `archaism pilot-index` | Build the quotation-masking reference indexes | Memory-heavy; see below |
| 9 | `archaism pilot-build` | Era training sets and the test set, for k = 12, 8 and 6 | Minutes |
| 9b | `archaism pilot-build --k 8 --variant no_liu full` | Robustness training sets: Mid-Tang without 劉禹錫, and full-size eras | Minutes |
| 10 | `archaism leak-check` | Must print "leak check passed" before any scoring | Minutes |
| 11 | `archaism train-lms` and `archaism train-lms --k 8 --variant no_liu full` | KenLM character 5-gram models: 4 eras × 3 seeds × 3 channels at each k, into `data/models/` | About 15 minutes on 4 cores |
| 12 | `archaism score --k 8 --subset sanity` then `archaism sanity` | Sanity check on the held-out texts. Must pass before anything else | A minute |
| 13 | `archaism score` and `archaism score --k 8 --variant no_liu full` | Surprisal of every test chunk under every model: `data/scores/` | Minutes |
| 14 | `archaism results` and `archaism results --k 8 --variant no_liu full` | Linguistic dates, relative gaps with bootstrap intervals, within-author contrast: `results/` (committed; numbers only, no text) | Minutes |
| 16 | `archaism index` | Archaism index, the replacement headline statistic ([archaism-index.md](archaism-index.md)): reads the result tables written by step 14 and adds `index_*.tsv` and `results/index_summary.json`. Needs no models or texts | Seconds |
| 15 | `archaism blind` | Blind pairwise test. Needs the uncommitted pairs file and key in `data/pilot/blind/`; checks every passage against its committed hash first | Seconds |

**KenLM.** Steps 11 to 15 need KenLM's `lmplz` and `build_binary` and its Python module. On Ubuntu: `apt install build-essential cmake libboost-program-options-dev libboost-system-dev libboost-thread-dev libboost-test-dev zlib1g-dev libbz2-dev liblzma-dev`, then `git clone https://github.com/kpu/kenlm && cd kenlm && mkdir build && cd build && cmake .. && make -j4 lmplz build_binary`, and `export KENLM_BIN=$PWD/bin`. On macOS use Homebrew's `boost` and `cmake`. For the Python module on Python 3.12 or later, the bundled Cython file is too old: `pip install cython && cython --cplus -3 python/kenlm.pyx -o python/kenlm.cpp && pip install .` from the kenlm folder (checked with Python 3.13 on 2 December 2026, kenlm commit 4cb443e).

`archaism --results <folder> ...` writes result tables to another folder (default `results/`); the confirmatory run uses `results/confirm` and `--config config/confirmatory.toml` so the pilot tables are kept. The whole confirmatory run is one script, `scripts/confirmatory_run.sh` ([confirmatory-run.md](confirmatory-run.md)).

Steps 1 to 4 can be limited to the pilot texts with `--pilot` instead of `--all`, which takes under a minute, but quotation masking is only as good as the reference corpus, so the real run should fetch everything.

Useful checks along the way: `archaism pieces-report -v KR4c0044` lists every piece of a text with its title and genre tag; `archaism orthography-report --a SBCK --b WYG` lists characters whose frequency differs sharply between two witnesses (candidates for the variant table).

**CBDB licence.** The academic CBDB release is CC BY-NC-SA 4.0, but since 20 August 2026 data newer than the current standalone release is under stricter CBDB-specific terms. The `latest.json` file on 30 November pointed at a 28 November 2026 build, newer than the June 2026 standalone release (BJ 20260602). Use `--url` and `--sha256` to pin a release covered by CC BY-NC-SA, and record which one in `docs/data-sources.md`. Nothing derived from CBDB is committed to this repository.

## What each step does, in plain terms

### Choosing an edition (step 3)

Each Kanripo text is a GitHub repository, and each branch of it is one printed witness. The fetcher takes the first branch that exists in this order: SBCK (四部叢刊), T and CBETA (大正藏), ZTDZ and HFL (道藏), WYG (四庫), then Kanripo's own `master`. A branch counts as missing if it is a stub: KR4c0076 (李商隱) has an SBCK branch with 60% of its juan files empty, so the fetcher falls back to WYG and notes why in the manifest. The edition actually transcribed is read from the page-break tags, because the file header can be wrong (KR4c0076's WYG files say "BASEEDITION SBCK"). A test text can be forced to a witness with `branch = "WYG"` in `config/pilot.toml`.

### Cleaning (step 4)

Removed, because it is not the author's language: page breaks and markup; everything in parentheses, which in Kanripo is interlinear commentary, collation notes and fanqie (朱熹's 考異 in 韓愈, 裴松之 on 三國志, 劉孝標 on 世說新語); Taisho apparatus lines; 四庫 提要, later prefaces and tables of contents; and, by default, appendices, 外集 and 補遺. Commentary can be half a text: the 韓愈 SBCK repository has 342,000 characters, and about 166,000 remain once commentary, front matter and appendices are removed.

Then characters are normalised: uncoded characters (`&KR0058;`) are replaced from the KR-Gaiji list; glyph variants are mapped to one form ([config/variants.tsv](../config/variants.tsv)); Qing taboo substitutions are merged ([config/merge_classes.tsv](../config/merge_classes.tsv)); and everything that is not a Chinese character is dropped, punctuation included. Most Kanripo witnesses are unpunctuated, so punctuated ones are made to match.

Collections are split into pieces by their titles. Titles in these editions are indented, but so is commentary (水經注's 注) and some quoted text (the 國語 passages in 柳宗元's 非國語). The rule that separates them: an indented line is a title only if it does not fill the printed line and does not continue a full indented line above it. Each piece then gets a genre from its title's ending (書, 序, 記, 墓誌銘, 表, 狀 ...), or from the collection's own section heading.

### Dating (steps 5 to 7)

Kanripo dates people, not texts. Each author or translator is looked up in CBDB by name and alternate names, keeping only people whose dates fit the catalog's dynasty. One candidate is a match; several are ranked by CBDB's own person-to-text links and by agreement with the catalog's dates; a tie is left "ambiguous" for a person to settle in [config/person_overrides.tsv](../config/person_overrides.tsv). The date rules and tiers are those in data-sources.md, with three additions marked as proposals there (death-only, birth-only and floruit rules).

Catalog dates are not trusted on their own. The catalog gives 柳宗元 as 733 to 819; the right dates are 773 to 819. Any disagreement over two years between catalog and CBDB is flagged `catalog_cbdb_mismatch`, and CBDB wins. Without a CBDB link, nothing reaches Tier A.

### Quotation masking (step 8)

**What a k-gram is.** A run of k characters in a row. 學而時習之不亦說乎 contains the 4-grams 學而時習, 而時習之, 時習之不, and so on: one starting at every position.

**The rule.** A stretch of text is masked if any k-gram in it also occurs in a text dated earlier. With k = 8, anything copied word for word from an older book, eight characters or longer, disappears. Results are reported at k = 12, 8 and 6. Smaller k masks more, including ordinary stock phrases; if the archaism gap survives at k = 6, it is not quotation.

**How it is done quickly.** Each k-gram is turned into one large number by a fixed arithmetic recipe (a hash), so that "has this string appeared before?" becomes "is this number in a sorted list?". Looking a number up in a sorted list of a billion numbers takes about thirty comparisons, by repeatedly halving the list. Two different strings can in principle give the same number, but with 64-bit numbers the chance is about one in ten billion per lookup, and the leak check re-checks every hit as a real string anyway.

**Which texts count as earlier.** A text with earliest date D is checked against every text whose *latest* possible date is before the last cut-off year at or below D (cut-offs are listed in `config/pilot.toml`). 韓愈 (earliest date 788 once CBDB is linked) is checked against everything dated wholly before 780.

**Explicit quotations.** A short quotation (shorter than k) slips past this, so after a formula naming a book (詩曰, 書云, 傳曰, 語曰 ...) the next k − 1 characters are masked too. People's names (孔子曰, 子曰) are not formulas here: in the 論語 they introduce speech, not a quotation.

**Memory.** Each index holds 8 bytes per distinct k-gram. A reference corpus of 200 million characters needs about 1.6 GB per index, and step 8 builds one index per cut-off year for each k.

Masked characters stay in place (they are context for their neighbours) but are not scored and not counted in training budgets. In the training files each unmasked stretch becomes its own line, so the model never learns an n-gram that crosses a mask.

### Era training sets (step 9)

For each era the pool is every eligible text (see [pilot-texts.md](pilot-texts.md)), masked. Every era then gets the same number of characters, set by the smallest era, because a model trained on more text is more confident, and that alone could make one era look closer to everything. The equal-sized sets are drawn at random, piece by piece, three times with different random seeds, so results can be checked for luck of the draw. No single Kanripo division may supply more than half of an era, so the huge Buddhist canon cannot swamp an era. Output: `data/pilot/k8/eras/<era>/seed1.txt` and so on, one stretch of text per line with characters separated by spaces, which is the input format KenLM expects for a character model.

### Test set (step 9)

Every piece of every test text, masked against earlier texts, cut into chunks of 300 unmasked characters (a last chunk under 150 is merged into the one before). Each chunk records author, group, title, genre, whether the genre is one of the five shared genres, the masked spans and the text's date. Output: `data/pilot/k8/test.jsonl`.

### Leak check (step 10)

Pilot rule 3: no 8-character string of any (unmasked) test passage may occur in (unmasked) training text. On the pilot sample the raw check found about 2,000 such strings at k = 8, almost all official titles and formulae shared between Tang 表狀 and Tang administrative texts (同中書門下平章事, 上柱國賜紫金魚袋, the 建中元年正月五日制 that 陸贄 and 權德輿 cite), plus real reuse (孟子 quoting 論語). Dropping every training piece with a hit removed whole chapters of the 論語. So, proposed: `leak.mask_in_training = true` masks exactly the overlapping 8-character strings in the training text before it is written. That removed about 1% of training text on the pilot sample and leaves the test passages untouched. The check then runs as an independent verification and must pass. With the option off, `archaism leak-check --write-exclusions` instead drops the training pieces involved.

## Trial runs in the cloud, 30 November 2026

**Pilot texts only (45 texts).** Fetch 6 seconds; clean 6 million characters; indexes 35 seconds; build and leak check under a minute. With only these 45 texts as reference, masking is incomplete (about 1 to 7% of each text masked at k = 8), and with no CBDB link every text is Tier B. Equal era budget came out at about 430,000 characters, set by the Warring States era. Leak check: 0 hits at k = 12, 8 and 6 with `mask_in_training` on.

**All of Kanripo (k = 8 only, still without CBDB).** Fetching 9,342 texts took about 40 minutes with 16 parallel downloads and 3.4 GB of disk; 806 catalog IDs have no public repository. Cleaning took under 2 minutes on 4 cores and left 693 million characters. The k = 8 masking indexes took 4 minutes and 1.5 GB on disk; the largest (texts before 780) holds 44 million distinct 8-grams from 1,327 dated texts. Era build and leak check took about 20 seconds each. The leak check passed.

Characters available per era after masking, before equalising:

| Era | Texts | Characters | Note |
|---|---|---|---|
| Warring States | 12 | 648,000 | Set the budget for every era (superseded, see below) |
| Western Han | 12 | 933,000 | |
| Eastern Han to Jin | 474 | 13.6 million | 10.7 million of it Buddhist translations, so the half-share cap matters |
| Southern and Northern Dynasties | 190 | 7.3 million | |
| Mid-Tang contemporaries | 22 | 1.3 million | Thin: without CBDB only texts with catalog dates inside 750–850 qualify. CBDB linking should add more |

So the equal budget at full scale is about 650,000 characters per era, set by the Warring States (the Warring States draw reached 567,000 because its 子部 texts hit the half-share cap). Masking removed only 1 to 2.4% of each test author's text at k = 8 (韓愈 1.1%, 柳宗元 2.0%, 陸贄 2.4%). Without CBDB the test texts are dated by dynasty and masked only against texts before 618, so these figures will rise somewhat once CBDB dates move the cut-off to 780.

**After merging Warring States and Western Han (2 December 2026).** The classical era (−475 to 8) has 36 texts and 2.1 million characters. Why Warring States alone was small: nothing was lost to editions or masking (左傳 keeps 165,000 of its 170,000 characters, and masking removed 1 to 3% of each text). The era was small because most pre-Qin texts are composite and were Tier C (莊子, 老子, 禮記, 公羊, 穀梁, 戰國策), and the catalog dates 管子 and 晏子春秋 by their legendary authors (管仲 d. −645, 晏嬰 d. −500), which put them before the window. With the wider window those composite texts fall inside it and are now Tier B, and 管子 and 晏子春秋 have hand dates (config/date_overrides.tsv). Three plain-text classics (儀禮, 公羊傳, 爾雅 正文) have no public Kanripo repository. The budget is now 1.33 million characters per era, set by Mid-Tang (22 texts); Mid-Tang's own draw reaches 1.15 million because 通典 hits the half-share cap. The leak check still passes and the blind-test passages are unchanged.

Test chunks in the five shared genres, by author: 韓愈 330, 柳宗元 404, 獨孤及 196, 陸贄 248, 權德輿 471, 李商隱 126, 白居易 244, 元稹 176.

## First CBDB run, on Simon's Mac, 5 December 2026

CBDB build of 30 May 2026 (see data-sources.md). Steps 1, 2, 5, 6 and 7 only; no texts were needed.

**Match rate.** 2,960 distinct authors and translators: 1,984 matched (67%), 2 settled by hand in `config/person_overrides.tsv`, 140 ambiguous, 834 with no CBDB candidate. By division: 經 85%, 史 77%, 子 70%, 集 91%, Buddhist canon 15% (most translators are not in CBDB, so Buddhist translations stay dynasty-dated, Tier B). 322 matched persons have no year at all in CBDB. Texts dated: Tier A 2,082, Tier B 3,371, Tier C 4,695.

**Pilot texts.** All eight test authors are now Tier A on CBDB dates: 韓愈 768–825, 柳宗元 773–819, 獨孤及 725–777, 陸贄 754–805, 權德輿 761–818, 李商隱 813–858, 白居易 772–846, 元稹 779–831 (via an override, because the catalog spells him 元禛). 李肇 and 趙璘 stay Tier B (CBDB gives only a death year or floruit). 65 texts (42 Tier A, 23 Tier B) now lie wholly inside the Mid-Tang window 750–850, against 22 before CBDB.

**Catalog against CBDB.** 137 texts carry `catalog_cbdb_mismatch`. Among pilot texts: 柳宗元 (catalog 733, CBDB 773), 獨孤及 (catalog 715–767, CBDB 725–777) and 司馬遷 (catalog born −145, CBDB −135). Most large disagreements elsewhere are catalog errors (李攀龍 born "1414" for 1514; 葉顒 given the Song namesake's dates), but not all: CBDB has 李賀 as 805–831 and 顏之推 dying in 579, and links 疑耀 to a 張萱 of 1459–1527 where the catalog has 1558–1641.

**Two linking bugs fixed.** (1) A CBDB person with no dates and dynasty 未詳 passed the dynasty filter, so 陳壽, 王充, 揚雄, 王逸, 崔鴻 and 姚最 were "matched" to anonymous namesakes with no dates, which also threw away the catalog's dates. Such a person now counts only with a CBDB text link. (2) A lone candidate was accepted whatever its dates: 托克托 (the historian 脫脫, 1314–1355) was matched to a different 脫脫 who died in 1307. Now, if the winner's life dates differ from the catalog's by more than 10 years and no CBDB text link confirms the person, the link is left ambiguous for a person to settle. This catches 托克托, 葛洪, 顏之推 and 李賀; 柳宗元 is unaffected because CBDB links him to his collection.
