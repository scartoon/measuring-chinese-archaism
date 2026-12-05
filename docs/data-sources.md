# Data sources manifest

Status: **pipeline built, trial runs done** (30 November 2026; see [pipeline.md](pipeline.md)). Assessed 29 November 2026. Figures marked *checked* were verified on 29 November 2026; *approximate* ones are from memory and need confirming. Source: section 3 of the [scoping report](scoping-report.md).

Corpus texts are never committed to this repository. `archaism fetch` downloads them into the git-ignored `data/` directory and records, for every text, the witness (git branch), the exact commit, the edition actually transcribed and the retrieval time in [`manifests/kanripo_editions.tsv`](../manifests/kanripo_editions.tsv), which is committed. `archaism fetch --pinned` rebuilds exactly the same corpus from it. The retrieval log at the bottom of this file summarises each run.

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

**Findings from the 30 November 2026 fetch.** In Kanripo each witness of a text is a git branch of its repository (`SBCK`, `WYG`, `T`, `ZTDZ`, `master`, ...). The catalog lists only one edition per text and undercounts: it names SBCK for 135 texts, but the 韓愈 (KR4c0044), 陸贄 (KR4c0039), 元稹 (KR4c0068) and 白居易 (KR4c0069) repositories all have SBCK branches the catalog does not mention. So `git ls-remote` is the authority on which witnesses exist. Some branches are stubs (李商隱 KR4c0076's SBCK branch has 60% of its juan files empty), and file headers can misstate the edition (KR4c0076's WYG files say BASEEDITION SBCK); the page-break tags (`<pb:KR4c0076_WYG_003-1a>`) are reliable. 史記 (KR2a0001) exists only as `master`, a punctuated text from the TLS project without commentary.

The edition is part of the measurement. Kanripo often holds several witnesses (for example both 四部叢刊 and 文淵閣 四庫 for the 劉蛻 collection). 四庫 editions were edited in the Qianlong era, with politically motivated word changes and character normalisation. Rules:

1. Prefer 四部叢刊 or another pre-Qing witness where Kanripo has one; fall back to 四庫 and record it.
2. Record the edition and the Kanripo repository commit for every text used.
3. Never mix witnesses of one text within a single model.
4. Implemented order of preference (proposed here): SBCK, then T/CBETA (Buddhist canon), ZTDZ/HFL (Daoist canon), WYG, then Kanripo `master`. A branch that is a stub (under 2,000 characters, or over a quarter of its juan files nearly empty) is skipped. A test text can be pinned to a witness in `config/pilot.toml`.

## Dating rules

Kanripo dates people, not texts. Each text gets a date range and a record of which rule produced it, so every result can be restricted to texts dated by the stronger rules.

**Linking to CBDB.** Parse the catalogue responsibility line (e.g. 「（唐）王績」, role 撰) into name and dynasty; query CBDB by name and dynasty, including the alternate-name table. One candidate is a match. Several are ranked by the person-to-text table, overlap of catalogue and CBDB dates, and office or place in the title. An LLM may help choose among two or three candidates, but a rule or a person confirms.

**Date range, by rule:**

| Rule | Range |
|---|---|
| Both life dates known | Age 20 to death |
| Only CBDB index year | Index year ± 20 |
| Only death year (*proposed here*) | Death − 40 to death |
| Only birth year (*proposed here*) | Birth + 20 to birth + 70 |
| Only floruit, e.g. "fl. 806 - 820" (*proposed here*) | Floruit range ± 10 |
| Dynasty only | Dynasty span |
| Hand rule (*proposed here*), [config/date_overrides.tsv](../config/date_overrides.tsv) | Conventional range for plain-text classics with no listed author (論語, 左傳, 孟子 正文 ...); to be verified against a standard reference |
| Dated piece in a collection (preface, colophon, reign-year title such as 「元和十年」) | That year, converted by a deterministic reign-year table |

A model may find a date phrase in the text, but **no model may assign a date from its own knowledge**: that knowledge comes from the traditional datings under test.

**Tiers.** Tier A: single-author 別集 whose author has CBDB life dates, plus excavated texts. Tier B: dynasty only. Tier C: compiled, anonymous or disputed. Era models train on Tier A only; B and C are scored, never trained on. **Change accepted by Simon on 2 December 2026:** Tier B texts may also train an era model if their whole date range lies inside the era window. Without this, no Buddhist translation (translators are dated by dynasty) and no undated 筆記 could anchor any era, which defeats the wide, non-archaizing design. Implemented as `allow_tier_b` per era in `config/pilot.toml`.

Catalog dates are not reliable on their own: KR-Catalog gives 柳宗元 as 733 to 819 (correct: 773 to 819). A disagreement of more than two years between catalog and CBDB is flagged `catalog_cbdb_mismatch` and CBDB wins. Other flags: `uncertain_dynasty` (catalog has "唐?" or "隋 or 唐初期"), `multi_author`, `no_cbdb_match`, `ambiguous_cbdb`, `compiled_or_anonymous`, `commentary_in_text`, `disputed`. Disputed texts are listed in [config/disputed.tsv](../config/disputed.tsv). Compilations, commentaries and histories need hand rules, since the listed person may be a later compiler. Texts disputed on linguistic grounds (列子, Old Text 尚書, 孔叢子, 關尹子 and similar) never train.

**Hand-settled person dates (5 December 2026, on Simon's instruction).** Where CBDB or the catalog was wrong or silent for a pilot or confirmatory author, `config/person_overrides.tsv` fixes the dates, each row naming its source: 李賀 790–816 ([Britannica](https://www.britannica.com/biography/Li-He); CBDB had 805–831); 顏之推 531–591 ([CUHK Renditions](https://www.cuhk.edu.hk/renditions/authors/yanzt.html) 531–c.590, the [Harvard edition](https://ealc.fas.harvard.edu/publication/family-instructions-yan-clan-and-other-works-yan-zhitui-531-590s) 531–590s; CBDB had death 579), which makes 顏氏家訓 (held out) 551–591; 葛洪 283–343 ([Britannica](https://www.britannica.com/biography/Ge-Hong), agreeing with CBDB; catalog had 250–330); 司馬遷 c.−145 to c.−87 ([Britannica](https://www.britannica.com/biography/Sima-Qian); −135 is the main alternative birth year); 李翱 772–841 ([Britannica](https://www.britannica.com/biography/Li-Ao); 舊唐書 gives 841, some Qing scholars 836; CBDB had only index year 768). Plus 元禛 → 元稹 and 托克托 → 脫脫 from CBDB rows.

## Counting rules

These fix what a "character" and a "count" mean, so results are comparable across runs. They follow the scoping report; items marked *proposed* are not in the report and should be confirmed before the pilot.

1. **Unit.** The character is the unit for models, chunk sizes and training budgets.
2. **Normalisation.** Normalise variant characters to one standard (爲/為 and similar) before modelling; collapse known taboo substitutions (e.g. 玄 written 元 for the Kangxi emperor) into one token in all texts. The tables are versioned in the repository: [config/variants.tsv](../config/variants.tsv) (about 300 pairs in version 0; 3,128 in version 1, 5 December 2026, see below) and [config/merge_classes.tsv](../config/merge_classes.tsv). **Changed 30 November 2026:** 於/于 are *not* merged, although the report listed them as an example. 于 is the older form and its replacement by 於 is a real diachronic change, so merging them would erase exactly the kind of signal the project measures. Tang taboo substitutions (代 for 世, 人 for 民) are listed but off, since they are a genuine feature of Tang writing. All punctuation and markup are dropped and no sentence-boundary marker is kept, because most Kanripo witnesses are unpunctuated and punctuated ones must look the same. The variant table is the main cleaning task left: inspecting 韓愈 and 柳宗元 SBCK pieces turned up dozens of further variants (丗, 𥙊, 㓕, 䰟 ...), and `archaism orthography-report` lists candidates.
3. **Quotation masking.** Mask spans matching any character n-gram of length k in earlier-dated texts (k = 12, 8, 6; default 8), plus explicit quotation formulas. As implemented: a formula is a *book* name followed by 曰 or 云 (詩曰, 書云, 傳曰, 語曰 ...), and the k − 1 characters after it are masked, since the texts are unpunctuated and the end of the clause is not visible. Person names (孔子曰, 子曰) are left out: in pre-Han texts they introduce speech, and masking them removed a quarter of the 論語 in testing. Masked spans are excluded from scores and from training counts but kept as context.
4. **Training budget.** Every era model trains on the same number of unmasked characters (about 1.5 to 2 million for the pilot, set by the smallest era); larger eras are subsampled several times.
5. **Chunks.** Score in 300-character chunks; report a piece's median linguistic date and the spread across chunks. *Proposed:* chunk lengths count unmasked characters only, and a final chunk shorter than half the length is merged with the previous one.
6. **Genre.** Tag by title suffix (書, 序, 記, 說, 論, 表, 狀, 碑, 墓誌銘, 祭文, 傳); unresolved titles are tagged by hand or with LLM help, then checked.
7. **Function words.** The function-word channel keeps a fixed list of about 100 虛詞 (之 其 者 也 矣 焉 乎 哉 而 以 於 為 所 乃 則 既 便 將 把 是 底 了 著 這 那 …) and replaces every other character with a placeholder. The final list is versioned before the pilot.
8. **Leak check.** No 8-character string of a test passage may occur in training data outside masked quotations. *Proposed:* 8-character strings shared with any test or held-out text are masked in the training text before training (`leak.mask_in_training`); see [pipeline.md](pipeline.md).
9. **Division cap** (*proposed*). No single Kanripo division (經, 史, 子, 集, 道藏, 佛藏) may supply more than half of an era's training characters.

## Retrieval log

| Date | Source | Item | Version / commit | Edition | Notes |
|---|---|---|---|---|---|
| 2026-11-30 | Kanripo (GitHub) | KR-Catalog, KR-Gaiji | commits in [manifests/kanripo_meta.tsv](../manifests/kanripo_meta.tsv) | | Metadata |
| 2026-11-30 | Kanripo (GitHub) | All catalog entries: 9,342 repositories fetched; 806 catalog IDs have no public repository | per text in [manifests/kanripo_editions.tsv](../manifests/kanripo_editions.tsv) | WYG 3,085; T 2,469; CBETA 1,694; ZTDZ 1,502; SBCK 452; master 137; HFL 2 | Trial run in the cloud environment: 3.4 GB raw, 693 million characters after cleaning. Rebuild with `archaism fetch --all --pinned` |
| 2026-12-05 | CBDB (Hugging Face `cbdb/cbdb-sqlite`) | `history/cbdb_202605/cbdb_20260530.zip` → `cbdb_20260530.sqlite3`, 658,670 persons | zip sha256 `0bffe3bf07b373c277fab4c47bced23e71613f1abea19d6c9f6a76474f2b909e` | | Fetched on Simon's Mac. The last weekly build before the 2 June 2026 standalone release (BJ 20260602), chosen so that no data is newer than the CC BY-NC-SA release; `latest.json` pointed at a 28 November build. Not committed |

## Variant table, version 1 (5 December 2026)

Version 0 had about 300 hand-picked pairs. Version 1 adds 2,807, so that a text's edition cannot pass for its date. It applies from the confirmatory run on; the pilot results of 2 and 5 December were computed with version 0 and stay as they are (the blind-test passages are hashed in their version-0 form).

**Why it matters.** In every pilot text, 1 to 2.6% of the characters were still edition-specific glyphs after version 0 (韓愈 1.6%, 柳宗元 1.6%, 陸贄 1.2%, 白居易 2.0%; classical training texts 0.1 to 1.5%). Many have very different rates in the two main witnesses: the share of 𠋣 among 𠋣 and 倚 is 65% in 四部叢刊 texts and 1% in 四庫 texts; for 僞/偽 it is 58% against 5%; for 闗/關 13% against 58%. The era models and test texts come from different mixes of witnesses, so each such glyph is a small fake date signal. Several also hid function words from the function-word channel: 却 for 卻 (174,000 times in Kanripo), 无 for 無, 着 for 著, 个 for 個, 扵 for 於.

**Where the pairs come from.** Three published variant lists, cloned 5 December 2026: the Taiwan Ministry of Education 異體字字典 relations and the core list, both from the [cjkvi-variants](https://github.com/cjkvi/cjkvi-variants) repository (its `non-cognates.txt` used to exclude false pairs), and Unicode's Unihan `kZVariant` (the [unihan-database](https://github.com/unicode-org/unihan-database) repository). A candidate pair was kept only if the variant occurs at least 20 times in all of Kanripo.

**The rule that keeps different words apart.** A variant is merged automatically only if it is **not** encodable in Big5 and is **not** a standard character in the MOE lists, and its candidate standard forms have one clear winner (the most frequent in Kanripo by at least ten times). Big5 holds the MOE's common and less common standard characters, so anything outside it is not an independent word in the Taiwan standard. This protects every pair version 0 deliberately keeps apart (于/於, 余/餘, 云/雲, 后/後, 号/號 ...), and a test checks that.

**Checked by hand.** Every automatic pair with 1,000 or more occurrences (699 pairs, 95% of all changed characters) was read. Dropped because the variant can be a different word or the target was doubtful: 术 (zhú, a herb), 叁 and 叄 (參 or 三), 劵, 茋, 珉, 瘻, 煅, 勔 (a personal name), 噍, 峝, 茟, 浜, 号 and 医 (on the do-not-merge list), 惒, 掦, 籕, 义 (also 乂). Targets corrected: 夘→卯 (not 外), 廼→迺 (not 乃), 兖→兗, 刄→刃, 兑→兌, 陕→陝 (not 陜), 閧→鬨, 袠→帙. Added by hand from the ambiguous list, choosing the target: 吴→吳, 臯→皋, 勑→敕, 揺/摇→搖, 槩→概, 飬→養, 冐→冒, 様→樣, 𥙷→補, 挿/揷→插, 娯/娱→娛, 遡→溯, 譌→訛, 塜→塚, 廽→迴, 亰→京, 眎→視, 䖝→蟲, 姧→姦, 煗→暖, 皃→貌, 硏→研, 衺→邪, 偘→侃, 戹→厄; and seven Big5 pairs that are clearly one word: 羡→羨, 僣→僭, 蹔→暫, 凄→淒, 栖→棲, 毘→毗, 艷→豔. The third column of each new line records its source and frequency. Pairs below 1,000 occurrences were not read one by one.

**Judgement calls a reader may want to revisit.** Some merged forms are old spellings, not later edition habits: 无 (無), 辠 (罪, the form Qin replaced), 灋 (法), 徧 (遍), 弃 (棄), 靁 (雷). They are merged because they spell the same word, and transmitted editions apply them inconsistently. That differs from 于/於, which are kept apart because their use differs grammatically, not just in spelling. 𦙍 for 胤 is a Qing taboo form (四庫 98%, 四部叢刊 32%) and is merged like the other taboo forms.

