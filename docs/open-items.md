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

## Decisions to make before the pilot

Proposals for most of these are in [pilot-texts.md](pilot-texts.md) (30 November 2026); they wait on Simon.

- **The pilot text list**: test texts, era anchors, held-out sanity texts (proposed in pilot-texts.md).
- Representative year for each era (proposed: −350, −100, 200, 500, 800).
- The 古文 movement member list for leave-movement-out (proposed list in pilot-texts.md). Open question: does 劉禹錫 count as outside the movement?
- **Whether Tier B texts may train era models** if wholly inside the era window (proposed: yes).
- **Training budget**: accept about 650,000 characters per era, admit composite Warring States texts, or drop the Warring States era (pilot-texts.md, section 3).
- **Leak-check handling**: mask shared 8-character strings in training text (proposed), or drop whole training pieces.
- **於/于 kept distinct** in normalisation, against the report's example (see data-sources.md, counting rule 2).
- The final 虛詞 list for the function-word channel.
- Who chooses the blind-test pairs (Dar is the obvious candidate) and the famous/obscure split.
- Whether excavated texts join the pilot or wait for scale-up. (Buddhist translations are now in the proposed era anchors, from Kanripo's Taisho texts rather than CBETA directly.)

## Possible follow-ups (after the pilot)

- **Split the classical era.** The pilot merges Warring States and Western Han into one classical era (Simon, 2 December 2026). But 左傳-type and 史記/漢書-type prose differ a lot, and the schools claimed different models (韓愈's 「三代兩漢之書」, the Ming Archaists' 「文必秦漢」). Finer models, for example 左傳/國語-type versus 史記/漢書-type, could test which ancient model each school was actually imitating. Needs enough text per sub-era; revisit once the pilot shows a signal.

## Data work still to do

- **Extend the glyph-variant table** before scoring (config/variants.tsv is version 0). Use `archaism orthography-report` and Unihan's kZVariant/kCompatibilityVariant data. This matters most: edition orthography could otherwise pass for a date signal.
- Run the full pipeline on Simon's machine with CBDB (CBDB could not be reached from the cloud environment), then settle `ambiguous` and `none` links for the pilot authors in config/person_overrides.tsv.
- Verify the conventional dates in config/date_overrides.tsv against a standard reference.
- Spot-check piece splitting and genre tags for the ten test collections (`archaism pieces-report -v KR4c0044`).
- Write the scoring step (KenLM training on `data/pilot/k*/eras/`, then pilot-plan.md steps 4 to 6).
