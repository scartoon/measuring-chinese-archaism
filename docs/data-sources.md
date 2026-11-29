# Data sources manifest

Status: **assessed, nothing downloaded yet** (29 November 2026). Figures marked *checked* were verified on 29 November 2026; *approximate* ones are from memory and need confirming. Source: section 3 of the [scoping report](scoping-report.md).

Corpus texts are never committed to this repository. Download scripts will fetch them into the git-ignored `data/` directory, and each fetch will add a row to the retrieval log at the bottom of this file (source, repository or file, commit or version, edition, retrieval date).

## Sources

| Source | Role | Size | Licence / terms | Date and author metadata | Use |
|---|---|---|---|---|---|
| [Kanripo](https://www.kanripo.org/api) ([GitHub org](https://github.com/kanripo), one repository per text; [KR-Catalog](https://github.com/kanripo/KR-Catalog)) | **Backbone** | 10,148 catalog entries (*checked*: 經 733, 史 581, 子 888, 集 1,374, 道 1,722, 佛 4,850) | CC BY-SA 4.0 for "content created by us" (*checked*); underlying texts are public-domain classics | Title, responsible person with role (撰, 注, 編), dynasty, source edition (e.g. 四庫全書 文淵閣, 四部叢刊), sometimes life dates (*checked*: 9,004 person entries carry a dynasty, only 2,725 carry dates). The `#+DATE` header in each text file is the **digitisation** timestamp (2015), not composition date | Main text source. Fetch from GitHub; the Kanripo homepage reported its server down since 5 Feb 2026 and the API page carries a June 2026 redesign notice, so check which is current before relying on the API |
| [CBDB](https://cbdb.hsites.harvard.edu/download-cbdb-standalone-database) | **Dates** | 649,533 persons, release BJ 20260602 (*checked*) | Academic release [CC BY-NC-SA 4.0](https://cbdb.hsites.harvard.edu/cbdb-data-licensing-terms), about a year behind the commercial branch; newer data under stricter no-derivatives terms (*checked*) | Birth/death years, index year, dynasty, alternate names (字, 號), offices, places; a person-to-text table (*from memory, verify*) | Author life dates via linking (below). NC-SA terms apply to anything derived from it |
| [ctext](https://ctext.org/about.html) | Secondary, reference only | Curated pre-Qin/Han core plus a large OCR "Wiki" (*approximate*: tens of thousands of titles, billions of characters) | **Scraping forbidden;** the site says it will "intermittently intentionally return corrupted data" to scrapers. Bulk access only via paid API subscription (*checked*) | Per-text source edition; dynasty and author in its catalogue | **Do not scrape.** Silently corrupted data would poison the study. Use only via the API under its terms, if at all |
| [殆知閣](https://github.com/garychowcmu/daizhigev20) (GitHub mirror) | Cross-check only | About 2 GB of plain text in ten 藏 folders (*checked*) | No licence stated (*checked*); provenance undocumented | Folder category only; no author, dynasty or edition | Fill gaps or cross-check; never a source of dates; do not redistribute |
| CBETA (Buddhist canon) | Vernacular-leaning anchor | Not assessed | Not assessed | Translator-dated texts | Second reference frame (used by Wong & Lee). To assess |
| Excavated texts (郭店, 睡虎地, 馬王堆) | Securely dated early anchor | Small | Not assessed (transcriptions have their own licences) | Archaeologically dated | Tier A early anchors. To assess |
| [OpenQTS](https://aclanthology.org/2026.aacl-long.64.pdf) | Benchmark | Tang poetry | Not assessed | CBDB-linked periods for 72% of poems | Coverage benchmark for our own linking |
| Lüshi-1840 book list ([arXiv 2610.16201](https://arxiv.org/abs/2610.16201)) | Second opinion on dates | 12,262 books | Not yet released | Promised cleaned, re-dated list | Compare with our dates once released |
| 李斌 & 刘雪扬 2018 dated 漢語大詞典 citations | Possible lexical cross-check | 800,000+ era-tagged citations | Not public; ask the Nanjing Normal group | Era tags per citation | Schalmey-style lexical dating cross-check, if shareable |

## Editions

The edition is part of the measurement. Kanripo often holds several witnesses (for example both 四部叢刊 and 文淵閣 四庫 for the 劉蛻 collection). 四庫 editions were edited in the Qianlong era, with politically motivated word changes and character normalisation. Rules:

1. Prefer 四部叢刊 or another pre-Qing witness where Kanripo has one; fall back to 四庫 and record it.
2. Record the edition and the Kanripo repository commit for every text used.
3. Never mix witnesses of one text within a single model.

## Dating rules

Kanripo dates people, not texts. Each text gets a date range and a record of which rule produced it, so every result can be restricted to texts dated by the stronger rules.

**Linking to CBDB.** Parse the catalogue responsibility line (e.g. 「（唐）王績」, role 撰) into name and dynasty; query CBDB by name and dynasty, including the alternate-name table. One candidate is a match. Several are ranked by the person-to-text table, overlap of catalogue and CBDB dates, and office or place in the title. An LLM may help choose among two or three candidates, but a rule or a person confirms.

**Date range, by rule:**

| Rule | Range |
|---|---|
| Both life dates known | Age 20 to death |
| Only CBDB index year | Index year ± 20 |
| Dynasty only | Dynasty span |
| Dated piece in a collection (preface, colophon, reign-year title such as 「元和十年」) | That year, converted by a deterministic reign-year table |

A model may find a date phrase in the text, but **no model may assign a date from its own knowledge**: that knowledge comes from the traditional datings under test.

**Tiers.** Tier A: single-author 別集 whose author has CBDB life dates, plus excavated texts. Tier B: dynasty only. Tier C: compiled, anonymous or disputed. Era models train on Tier A only; B and C are scored, never trained on. Compilations, commentaries and histories need hand rules, since the listed person may be a later compiler. Texts disputed on linguistic grounds (列子, Old Text 尚書, 孔叢子, 關尹子 and similar) never train.

## Counting rules

These fix what a "character" and a "count" mean, so results are comparable across runs. They follow the scoping report; items marked *proposed* are not in the report and should be confirmed before the pilot.

1. **Unit.** The character is the unit for models, chunk sizes and training budgets.
2. **Normalisation.** Normalise variant characters to one standard (於/于, 爲/為 and similar) before modelling; mask known taboo substitutions (e.g. 玄 written 元 for the Kangxi emperor). The normalisation table is versioned in the repository. *Proposed:* strip modern punctuation and markup before counting, keeping sentence boundaries as a separate marker.
3. **Quotation masking.** Mask spans matching any character n-gram of length k in earlier-dated texts (k = 12, 8, 6; default 8), plus the clause after explicit quotation formulas (「…曰」, 「…云」 after a book or person name). Masked spans are excluded from scores and from training counts but kept as context.
4. **Training budget.** Every era model trains on the same number of unmasked characters (about 1.5 to 2 million for the pilot, set by the smallest era); larger eras are subsampled several times.
5. **Chunks.** Score in 300-character chunks; report a piece's median linguistic date and the spread across chunks. *Proposed:* chunk lengths count unmasked characters only, and a final chunk shorter than half the length is merged with the previous one.
6. **Genre.** Tag by title suffix (書, 序, 記, 說, 論, 表, 狀, 碑, 墓誌銘, 祭文, 傳); unresolved titles are tagged by hand or with LLM help, then checked.
7. **Function words.** The function-word channel keeps a fixed list of about 100 虛詞 (之 其 者 也 矣 焉 乎 哉 而 以 於 為 所 乃 則 既 便 將 把 是 底 了 著 這 那 …) and replaces every other character with a placeholder. The final list is versioned before the pilot.
8. **Leak check.** No 8-character string of a test passage may occur in training data outside masked quotations.

## Retrieval log

| Date | Source | Item | Version / commit | Edition | Notes |
|---|---|---|---|---|---|
| | | | | | Nothing downloaded yet |
