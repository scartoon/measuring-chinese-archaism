# Measuring Chinese Archaism

How deliberately, and how successfully, did Chinese writers imitate older language across two thousand years of Classical Chinese? This project tries to put a number on it.

> **Status (30 November 2026): scoping done; corpus pipeline built and trial-run; pilot text list proposed, awaiting Simon's corrections; no scoring yet.** The literature search found no prior work measuring archaism this way, so the project looks open. Nothing here is a result yet.

## Documents

| File | What it holds |
| --- | --- |
| [docs/scoping-report.md](docs/scoping-report.md) | The full scoping report: novelty check, the method explained from first principles, data assessment, risk handling, pilot |
| [docs/pilot-plan.md](docs/pilot-plan.md) | The pilot as a checklist, with pass/fail criteria fixed in advance |
| [docs/pilot-texts.md](docs/pilot-texts.md) | **Proposed** pilot text list (test texts, era anchors, movement list) and the decisions waiting on Simon |
| [docs/pipeline.md](docs/pipeline.md) | How to run the corpus pipeline, and what each step does in plain terms |
| [docs/related-work.md](docs/related-work.md) | Bibliography with citations and verification status |
| [docs/data-sources.md](docs/data-sources.md) | Data sources, licences, editions, dating and counting rules, retrieval log |
| [docs/open-items.md](docs/open-items.md) | Outreach log, things still to check, decisions pending |

## The idea

Written Classical Chinese (文言) was deliberately conservative while the spoken language kept changing, and several movements went further and explicitly tried to write like much older texts:

- the Tang–Song ancient-prose movement (古文運動: 韓愈, 柳宗元, later 歐陽修 and the Su family);
- the Ming Archaists (前後七子, whose slogan was 「文必秦漢」, "prose must follow Qin and Han");
- later Qing schools such as the 桐城派.

The project's central measurement is the gap between a text's **linguistic date** and its **actual date**:

1. Build a corpus of reliably dated texts.
2. Model the language of each era.
3. For every text, estimate its *linguistic date*: the era whose language it most resembles.
4. Compare that with the date the text was actually written. A text that reads older than it is shows archaism; one that reads newer shows vernacular intrusion.

## Questions to test

- Did the revival movements measurably pull prose backward, and for how long did the effect last?
- Which genres stayed frozen, and which drifted?
- Do known forgeries show a linguistic date later than the date they claim?

### Validation and test cases

- **Validation:** the "Old Text" (古文) chapters of the 尚書, shown to be a later forgery by 閻若璩 (《尚書古文疏證》). A working method should date them later than the "New Text" chapters.
- **Open test case:** the 列子, for which 楊伯峻 made a linguistic argument for a date well after its traditional attribution.
- Other contested texts may be added as the scoping progresses.

## Data

| Source | Role | Notes |
| --- | --- | --- |
| [Kanseki Repository](https://github.com/kanripo) (Kanripo) | Backbone | 10,148 catalogue entries with author, dynasty and edition; CC BY-SA 4.0 for Kanripo's own content. Its `#+DATE` headers are digitisation dates, not composition dates |
| [China Biographical Database](https://cbdb.hsites.harvard.edu/) (CBDB) | Author dates | 649,533 persons; academic release CC BY-NC-SA 4.0 |
| [Chinese Text Project](https://ctext.org/) (ctext.org) | Reference only | Scraping forbidden, and the site deliberately serves corrupted data to scrapers. Paid API only |
| 殆知閣 corpus | Cross-check only | No licence, no author or date metadata |

Details, edition rules and dating tiers are in [docs/data-sources.md](docs/data-sources.md).

## Known methodological risks and how they are handled

- **Quotation.** Archaizing writers quote old texts directly. Verbatim reuse of earlier texts is masked (character n-grams at k = 12, 8 and 6, plus explicit 「…曰」 formulas), and every result is reported at all three thresholds. If the gap disappears as masking tightens, archaism was quotation.
- **Circularity.** Leave-author-out and leave-movement-out era models, and a headline statistic that is *relative*: a text's linguistic date minus the median of its same-genre contemporaries.
- **Unreliable dating metadata.** Texts are ranked into tiers; era models train only on single-author collections with CBDB life dates and on excavated texts.
- **Genre.** Comparisons are within genre (tagged by title suffix) and, where possible, within author.
- **Vocabulary vs. grammar.** Separate function-word (虛詞) and content-word channels.
- **Editions and unequal data.** Characters are normalised, editions recorded, and every era model is trained on the same number of characters.

Full discussion in section 4 of the [scoping report](docs/scoping-report.md).

## The pilot

韓愈 and 柳宗元 against parallel-prose (駢文) contemporaries such as 陸贄 and 權德輿, within shared genres, scored by equal-sized character 5-gram era models (Warring States to Mid-Tang). Built in:

- a sanity check on held-out texts before anything else;
- a **blind pairwise test**: 20 to 30 pairs chosen by someone else, answer key committed as a hash beforehand, pass at 15 of 20; per-character surprisal shows what gave each call away, split into function and content words;
- a **famous-vs-obscure control**: if obscure passages drop to chance, the pilot fails;
- every test passage held out of training, with an 8-character leak check; our own models only, any pretrained LLM result flagged as contaminated;
- the Old Text 尚書 as the boss case: it should look old unmasked and late once quotations are masked;
- outside checks from the literature, such as 柳士鎮 2026 on 韓愈's choice questions.

See [docs/pilot-plan.md](docs/pilot-plan.md).

## Related work and novelty

A literature search in English, Chinese and Japanese (including CNKI and Wanfang) found the ingredients but not the project. The closest work:

- **BNU 典雅度 index** (Yang, Mo, Hu): ratio of perplexities under ancient- and modern-Chinese GPT-2 models, tracked across 《申報》 1872–1949. Same machinery, but two eras and the classical-to-vernacular switch.
- **Storey & Mimno 2020** (*Journal of Cultural Analytics*): Greek authors centuries apart who write alike. Author similarity, not dating.
- **Schalmey** (Trier): dating Literary Chinese by the first attestation of its words, aimed at forgeries. The main risk to novelty; worth asking directly.
- **谢序华《唐宋仿古文言句法》** (2011) and related papers: hand comparison of Tang–Song 古文 syntax with the 左傳. The qualitative hypothesis this project would quantify.
- **Zuoyu Tian's 2025 Indiana dissertation** on computational language change in ancient Chinese: not yet read; requested.

No one found treats the gap between linguistic and actual date as a measure of archaism across revival movements. Full bibliography in [docs/related-work.md](docs/related-work.md).

## Code

The `archaism` package (`src/archaism/`) downloads all of Kanripo with pinned commits, cleans and dates it, masks quotations, builds equal-sized era training sets and the held-out test set, and runs the leak check. Configuration and versioned tables live in `config/`; pinned editions in `manifests/`.

```bash
pip install -e '.[test]' && pytest -q
archaism fetch-meta --pinned && archaism catalog
archaism fetch --all --pinned && archaism clean --all
archaism cbdb-download --url … --sha256 … && archaism link-cbdb && archaism dates
archaism pilot-index && archaism pilot-build && archaism leak-check
```

Details in [docs/pipeline.md](docs/pipeline.md).

## Reproducibility and data policy

- **Corpus texts are never committed to this repository.** Source licences vary, and some (notably ctext.org) restrict redistribution. Instead the repository holds the download scripts and [`manifests/kanripo_editions.tsv`](manifests/kanripo_editions.tsv), which records the witness, git commit and retrieval date of every text. Downloaded texts live under `data/`, which is git-ignored. Nothing derived from CBDB (CC BY-NC-SA) is committed.
- Counting rules, normalization choices and dating evidence will be recorded alongside the code.
- Derived data (tables, scores, results) may later be released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) so that it can be cited.

## Licence

Code is released under the [MIT License](LICENSE). Third-party texts remain under their own licences and are not distributed here.
