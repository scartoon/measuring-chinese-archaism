# Pilot plan: Tang 古文 versus parallel prose

Status: **data pipeline built, text list proposed, no scoring yet** (30 November 2026). Planned 29 November 2026. This turns section 5 of the [scoping report](scoping-report.md) into a checklist. Where this file goes beyond the report it says so ("proposed here"). The pass and fail criteria below are fixed now, before any scoring, and should not be edited after step 4 has been run except to record results.

## The question

Do 韓愈 and 柳宗元 read measurably older than their parallel-prose (駢文) contemporaries writing in the same genres, once quotation is removed? And can a model tell, blind, which of two passages is doing the impression, and show what gave it away?

The movement's own programme makes a sharp prediction. In 《答李翊書》 韓愈 says he read nothing but 「三代兩漢之書」 yet insists on 「惟陳言之務去」. Read as a hypothesis (our inference, not the letter's claim), that predicts language that sounds Han while quoting Han rarely: an archaism gap that survives quotation masking almost intact. Wording checked 30 November 2026 against 《朱文公校昌黎先生文集》 卷十六 (四部叢刊 text, Kanripo KR4c0044): 「始者非三代兩漢之書不敢觀，非聖人之志不敢存」 and 「惟陳言之務去，戞戞乎其難哉」 (the SBCK print writes 戛 as 戞).

## Ground rules

1. **Own-trained models only for the main claims.** Era models are character 5-gram KenLM models trained here. Any pretrained LLM (DPLM, the Lüshi-1840 model, general LLMs) has very probably seen these texts and the scholarly verdicts on them. If one is used at all, its results are labelled **contaminated**, reported separately, and never used as evidence for the main claims.
2. **Every test passage is held out of training.** That covers all blind-test passages, the step 3 targets when they are scored, and all 尚書 text (New and Old Text chapters alike).
3. **Leak check, mechanical.** Before scoring, confirm that no 8-character string of any test passage occurs in the era-model training data, apart from masked quotations. Any hit blocks the run until it is explained.
4. **Equal training size.** Every era model gets the same number of characters (roughly 1.5 to 2 million, set by the smallest era). Large eras are subsampled, repeated over several random subsamples.
5. **Same preprocessing everywhere.** Characters are normalised to one standard, known taboo substitutions masked, and the edition of every text recorded (see [data-sources.md](data-sources.md)).
6. **Quotation masking in training and test.** Mask verbatim reuse against all earlier texts at k = 12, 8 and 6 (k = 8 is the default), plus a pass for explicit quotation formulas (「…曰」, 「…云」). Masked spans are dropped from scoring, not deleted, so neighbours keep their context.
7. **Leave-author-out and leave-movement-out.** No author is scored by a model that saw their own works. The Mid-Tang contemporary model excludes the 古文 movement, using a member list fixed in advance from literary history (precursors 獨孤及 and 梁肅 included).
8. **Linguistically disputed texts never train.** 列子, the Old Text 尚書, 孔叢子, 關尹子 and similar are test cases only.

## Steps

### 1. Era models (weekend 1)

Candidate eras and anchor texts, from the report:

| Era | Anchor texts |
|---|---|
| Warring States | 論語, 孟子, 莊子 inner chapters, 荀子, 韓非子, 左傳 |
| Western Han | 史記, 新書, 鹽鐵論, 淮南子 |
| Eastern Han to Jin | 論衡, 潛夫論, 三國志 |
| Southern and Northern Dynasties | 世說新語, 顏氏家訓, 洛陽伽藍記 |
| Mid-Tang contemporaries | Tang writers outside the movement, plus Tang biji |

Hold out one text per era for step 2. Representative years for each era are needed for the weighted date; they are not fixed in the report and should be chosen and recorded before scoring (proposed here).

The concrete, wider anchor lists (including 筆記, Buddhist translations and administrative texts), the held-out texts and the proposed representative years are in [pilot-texts.md](pilot-texts.md) and `config/pilot.toml`, as a proposal for Simon to correct.

### 2. Sanity check

Score the held-out texts. Pass if each gets the right era or a neighbour, and the Spearman rank correlation between linguistic and actual dates across them is at least 0.8. Nothing else runs until this passes.

### 3. Target set (weekend 2)

From Kanripo's Tang 別集:

- **古文 writers:** 韓愈, 柳宗元; precursors 獨孤及, 梁肅.
- **Parallel-prose contemporaries:** 陸贄, 權德輿; 李商隱's 駢文 as a later parallel-prose control.
- **Plain-style, non-movement:** 白居易, 元稹.
- **Vernacular-leaning control:** two or three Tang biji.

Split collections into pieces, tag genre by title suffix, and keep the genres all groups share: 書, 序, 記, 碑誌, 表狀. Prefer 四部叢刊 or other pre-Qing witnesses over 四庫 where Kanripo has both, and record which was used.

### 4. Score

Cut each piece into 300-character chunks. Score every chunk under every era model, in three channels (full; function-word only, about 100 虛詞 kept and everything else a placeholder; content only), at k = 12, 8 and 6. Compute each chunk's linguistic date and the piece's median and spread.

### 5. Compare

Headline statistic: the **relative gap**, a piece's linguistic date minus the median linguistic date of parallel-prose contemporaries in the same genre. Uncertainty by bootstrap over pieces (1,000 resamples, middle 95%). Also report the within-author contrast: 韓愈's 書 and 序 against his own 表狀.

### 6. Validation, the boss case (weekend 3, optional)

Train era models without any 尚書 text. Score the 28 New Text chapters against the 25 Old Text (古文) chapters. 閻若璩's case was that the Old Text chapters were stitched together from quotations of the classics preserved in other books. So the prediction is two-sided: unmasked, the forgery should look old; masked, the connecting prose that remains should date far later than Western Zhou, plausibly to the Wei–Jin era of its appearance in the early 4th century. The same attribution lists as the blind test (below) should show which constructions in the connecting prose give it away. It fooled readers for some thirteen centuries; the question is whether it fools the model once quotations are masked. 郭爱涛's 2013 PhD on 虛詞 in the 《尚書孔傳》 may supply features to check.

## The blind pairwise test (Dar's round)

**Setup.** Someone other than the person running the models chooses 20 to 30 pairs. Each pair is the same genre, within about 30 years, at least 300 characters after masking, one side from a 古文 writer and the other from a parallel-prose or plain-style contemporary. Quotations are masked before the scorer sees anything.

**Hashed answer key.** The chooser writes the key to a file and publishes only its SHA-256 hash before scoring, for example `sha256sum answer_key.txt`, with the hash committed to this repository (proposed here: in `pilot/answer_key.sha256`). After scoring, the key itself is committed and anyone can check it matches.

**Decision rule, fixed in advance.** For each passage, compute the average per-character surprisal under the Mid-Tang model minus that under the Han model. The passage with the larger number is called the archaizer. No other judgement is allowed.

**Pass bar.** With 20 pairs, **15 or more correct** (chance probability about 2%; 14 would be about 6%). With 30 pairs, 20 or more (about 4.9%). Optional extra: a human reader who knows Classical Chinese but not the key makes the same calls, so the model is compared with a reader as well as with chance.

**Attribution: what gave it away.** For each character, compute its surprisal under the Mid-Tang model minus its surprisal under the Han model. Show the top ten characters and short n-grams per passage, highlighted in the text. Then sum the scores by channel: how much of the passage's lean toward Han comes from **function-word** positions and how much from **content** words. Giveaways that are mostly 虛詞 and constructions (者…也 judgements, sentence-final 矣 and 焉, absence of 便 or disposal 將) mean the model is reading grammar; mostly rare classical words mean vocabulary. An n-gram model judges a character partly by its neighbours, so attributions belong to short spans, not isolated characters.

**Misses are data.** A non-archaizer called archaic shows what the model mistakes for archaism (probably allusion-heavy parallel prose). An archaizer it misses fooled the machine.

## Famous versus obscure (Dar's memorization control)

A model that scores well on famous passages may only be recognising them ("it recognised the mugshot"). At least half the blind pairs use obscure passages, with titles, authors and internal names stripped: minor Tang 別集 in Kanripo that are rarely anthologised, or pieces outside 《古文觀止》 and 《唐宋八大家文鈔》. Report hit rates separately for famous and obscure pairs. **If the model clears the bar on famous pairs but drops to chance on obscure ones, the pilot has failed, whatever the overall score.**

## External checks

These come from the literature search and give outside evidence to compare the model's attributions against. None is computational.

- **柳士镇 2026** (《长江学术》 2026(1)): 韓愈's choice questions follow Qin–Han usage; of the post-Han disjunctive connectives he uses only 為, never colloquial 為是, 為當 or 為復. The pilot's attribution lists and function-word channel should be consistent with this; a quick count of these connectives in the target set is a cheap check (proposed here).
- **张钊 2026** (《北京师范大学学报》): hand-counted rate of 隔句對 for nine early Tang 復古 writers, an outside check on the 古文-versus-parallel-prose contrast. Parallelism should also be measured separately as a formal feature, so a 駢文/古文 difference is not misread as a date difference.
- **谢序华 2011, 2013**: hand comparison of Tang–Song 古文 syntax with the 左傳 (subject expression, pronouns); mine for features to check.

## What counts as encouraging (fixed in advance)

The pilot is encouraging if all five hold:

1. The sanity check passes (step 2).
2. 韓愈 and 柳宗元 read older than parallel-prose contemporaries within genre, with a 95% interval excluding zero and a margin of at least one era step (roughly two to three centuries).
3. The gap shrinks by less than half when masking goes from k = 12 to k = 6.
4. The within-author contrast agrees: 韓愈's 書 and 序 read older than his 表狀.
5. The blind test clears its bar (15 of 20, or 20 of 30), with attribution lists a reader can check, **and** the obscure pairs do not drop to chance.

Either outcome of the function-word channel counts as a finding: a gap there means imitation reached grammar; a gap only in the content channel means it was lexical.

The pilot is discouraging, and the design should be rethought before scaling to Song and Ming, if parallel-prose writers read as old as the 古文 writers (the model is measuring register, not period imitation), or if the gap vanishes under masking (archaism was quotation).

## Outputs

Proposed here, to keep results reproducible: scripts under `src/`, a fixed configuration file recording eras, representative years, character budget, k values and the movement member list, and result tables under `results/` (derived data, possibly CC BY 4.0 later). Texts themselves stay in the git-ignored `data/`.

Built 30 November 2026: the scripts are the `archaism` package in `src/archaism/`, the configuration is `config/pilot.toml`, and [pipeline.md](pipeline.md) explains how to run each step. Steps 1 (data side) and 3 (target set) are implemented up to the point where KenLM training begins; scoring (steps 4 to 6) is not yet written.

## Implementation notes (30 November 2026)

These do not change any pass or fail criterion above. They record where the build had to go beyond the report, all marked as proposals in [pilot-texts.md](pilot-texts.md) and [data-sources.md](data-sources.md):

- **Decisions.** Simon accepted every proposal below on 2 December 2026 (see [pilot-texts.md](pilot-texts.md), section 3).
- **Training budget (rule 4).** The Warring States era alone supplied only about 650,000 characters. On 2 December 2026 Simon merged Warring States and Western Han into one classical era (−475 to 8), which has 2.1 million characters. The equal budget is now about 1.33 million, set by Mid-Tang. Step 1's era list therefore has four eras, not five, and step 2's sanity check holds out two texts (孟子, 鹽鐵論) for the classical era.
- **Leak check (rule 3).** Tang 表狀 share thousands of official titles and formulae with Tang administrative texts. Proposed handling: mask the shared 8-character strings in the training text, so that test passages are untouched and the check passes as an independent verification.
- **Tier B in era models (rule 7 and data-sources.md).** Proposed, so that dynasty-dated non-archaizing material can anchor eras.
- **梁肅** has no collection of his own in Kanripo, so he cannot be a test author; he stays on the movement list.

## Scoring rules fixed before scoring (2 December 2026)

Written and committed before any era model was trained. The code is `src/archaism/score.py` and `src/archaism/results.py`; their docstrings carry the same rules. Nothing here changes a criterion above; it makes each one computable without later choices.

**Equal training size, corrected.** The Mid-Tang era cannot fill the 1.33 million budget without breaking the 50% cap on any one Kanripo division (its 史部 texts, 通典 and 元和郡縣志, are 842,701 of its characters), so its training sets had come out at 1.15 million while the other eras had 1.33 million. A smaller model is more surprised by everything, which would have pushed every text away from Mid-Tang. The budget is now the largest size every era can supply under the cap, the same for all eras: 969,106 characters at k = 8 (771,570 in the run without 劉禹錫). That is below the report's hoped-for million; the full-size run checks whether size matters.

**Models.** Character 5-gram models trained with KenLM `lmplz` (modified Kneser-Ney smoothing, default settings, `--discount_fallback`), one per era, seed (three), channel and k. Main models at k = 12, 8 and 6. Robustness variants at k = 8 only: `no_liu` (Mid-Tang without 劉禹錫, KR4c0051, still equal sizes) and `full` (every era trained on all the text it can supply under the cap, one seed).

**Channels.** Function words are the list in `config/function_words.txt` (version 1, fixed today), position-blind. Function-word channel: every other character becomes a placeholder `X`. Content channel: every function word becomes a placeholder `F`. Training and test text get the same transformation.

**Surprisal.** Each unmasked stretch of a chunk is scored as its own sentence, as the training lines were cut, with no end-of-sentence token. A chunk's surprisal under an era is the mean over the era's seeds of the summed surprisal (bits) of its unmasked characters.

**Linguistic date.** Era weights proportional to 2^(−surprisal), uniform prior; the chunk date is the weighted mean of the representative years (−200, 200, 500, 800). A piece's date is the median of its chunk dates.

**Step 2, sanity check.** Full channel, k = 8, main models, scored before any target chunk. A held-out text's linguistic date is the median of its chunk dates; its actual date is the midpoint of its date range. Its assigned era is the one whose representative year is nearest; its true era is the one whose window contains its actual date. Pass: every held-out text is in its true era or a neighbour, and Spearman ≥ 0.8. `archaism results` refuses to run until this has passed.

**Step 5, relative gap.** Pieces in the five shared genres. Reference for each genre: the median piece date of 陸贄 and 權德輿 (李商隱 is later and from another edition, so he is reported, not used as reference). A piece's gap is its date minus that reference; an author's gap is the median of his piece gaps; negative means older. Bootstrap: 1,000 resamples of pieces within each author, reference recomputed each time, seed 20261202.

**Criteria 2 to 4 made exact.** Criterion 2: for 韓愈 and for 柳宗元 separately, the 95% interval lies below zero and the gap is at least 300 years (one era step: from the Mid-Tang representative year 800 to its neighbour's 500). Criterion 3: the combined 韓愈 and 柳宗元 gap at k = 6 is at least half the gap at k = 12, with the same sign. Criterion 4: the median date of 韓愈's 書 and 序 pieces is earlier than that of his 表狀 pieces (interval reported). The main result is the full channel; the function-word and content channels are reported alongside.

**Criterion 5, blind test.** 26 pairs (11 famous, 15 obscure), drawn 2 December 2026 and committed as hashes (`pilot/blind_test.sha256`); every passage is checked against its hash before scoring. Full channel, k = 8, main models, seeds averaged; "Han model" in the decision rule above is the classical model, by Simon's decision. Pass: at least 18 of 26 correct (chance 3.8%), and at least 10 of the 15 obscure pairs correct, the same hit rate as the overall bar, so that "the obscure pairs do not drop to chance" has a number.

## Replacement headline statistic (5 December 2026)

The 2 December linguistic date collapses on the full channel ([pilot-results.md](pilot-results.md)): over a 300-character chunk the era weights are all-or-nothing, so every piece median is 800 and criteria 2 and 3 fail. Simon approved replacing it on 5 December 2026. The replacement, the **archaism index**, and its criteria 1′ to 4′ (and 6′ for the confirmatory run) are fixed in [archaism-index.md](archaism-index.md), committed before the index was computed. Nothing above is edited: the 2 December criteria and their results stand as recorded, and the new criteria sit beside them. The confirmatory run, with CBDB dating, is prepared in [confirmatory-run.md](confirmatory-run.md).
