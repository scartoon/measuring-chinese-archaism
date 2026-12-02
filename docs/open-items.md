# Open items

Last updated 2 December 2026.

## People to consult

| Who | Why |
|---|---|
| Zuoyu Tian (Macalester College; IU PhD 2025) | His dissertation *Language Change in Ancient Chinese: A Computational Approach* is the one unread item that could touch the gap measure |
| Donald Sturgeon (Durham, Computer Science) | Whether anything closer exists, including in Chinese or Japanese, and whether ctext's parallel-passage data could be used for quotation removal under its terms |
| Tilman Schalmey (Trier) | Lexeme-based dating is the main risk to novelty if it extends to archaism |
| 李斌 / 刘雪扬 group (Nanjing Normal University) | Whether the 800,000+ era-tagged 漢語大詞典 citations can be shared for a lexical cross-check (optional) |

## Literature still to check

- **Tian 2025 dissertation** (ProQuest 32121467): get via library or ask the author; read for any use of dating error as a signal.
- **Schalmey**: find the dissertation or fuller publication behind the conference abstract; confirm year and venue.
- **典雅度 paper** (Yang, Mo, Hu, BNU): confirm venue and year; the copy read may be partial.
- **"Measuring Greekness"** (Leipzig 2017): confirm author (very probably Eleni Bozia).
- **GWU biji dating paper**: confirm authors and venue.
- **Lüshi-1840**: watch for the promised re-dated book list.
- Forward citations of Storey & Mimno and Tian & Kübler, once Semantic Scholar or Crossref is reachable.
- Items marked **[verify]** in [related-work.md](related-work.md).

The Chinese-database pass (Baidu Scholar, Google Scholar, CNKI overseas, Wanfang) is done and need not be repeated.

## Facts stated from memory, to verify before relying on them

- ctext's total size.
- Whether CBDB has a person-to-text table usable for linking. The linker uses BIOG_TEXT_DATA and TEXT_CODES if they exist and works without them; confirm on the real database.
- The Universal Dependencies Kanbun tagger.
- ~~The wording of 《答李翊書》~~: checked 30 November 2026 against the SBCK 朱文公校昌黎先生文集 卷十六 (Kanripo KR4c0044); both phrases are as quoted.
- Kanripo service status: homepage reported down since 5 Feb 2026; API page has a June 2026 redesign notice. GitHub works either way.

## Decisions made before the pilot (2 December 2026)

Simon accepted all proposals in [pilot-texts.md](pilot-texts.md) section 3: the text list as proposed (劉禹錫 stays in the Mid-Tang model, with one run without him); the 古文 movement list; Tier B texts may train era models; Warring States and Western Han merged into one classical era (budget 1.33 million characters, set by Mid-Tang); representative years −200, 200, 500, 800; leaked 8-character strings masked in training text only; 於/于 kept distinct; Claude draws the blind pairs by a fixed rule (src/archaism/blind.py); the blind test compares the Mid-Tang and classical models; equal training sizes for the main result plus a full-size check.

Still open:

- The final 虛詞 list for the function-word channel (a first list is fixed in code before scoring; see pilot-plan.md implementation notes).
- Whether excavated texts join the pilot or wait for scale-up.

## Possible follow-ups (after the pilot)

- **Split the classical era.** The pilot merges Warring States and Western Han into one classical era (Simon, 2 December 2026). But 左傳-type and 史記/漢書-type prose differ a lot, and the schools claimed different models (韓愈's 「三代兩漢之書」, the Ming Archaists' 「文必秦漢」). Finer models, for example 左傳/國語-type versus 史記/漢書-type, could test which ancient model each school was actually imitating. Needs enough text per sub-era; revisit once the pilot shows a signal.

## Data work still to do

- **Extend the glyph-variant table** before scoring (config/variants.tsv is version 0). Use `archaism orthography-report` and Unihan's kZVariant/kCompatibilityVariant data. This matters most: edition orthography could otherwise pass for a date signal.
- Run the full pipeline on Simon's machine with CBDB (CBDB could not be reached from the cloud environment), then settle `ambiguous` and `none` links for the pilot authors in config/person_overrides.tsv.
- Verify the conventional dates in config/date_overrides.tsv against a standard reference.
- Spot-check piece splitting and genre tags for the ten test collections (`archaism pieces-report -v KR4c0044`).
- Write the scoring step (KenLM training on `data/pilot/k*/eras/`, then pilot-plan.md steps 4 to 6).
