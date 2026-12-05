# The archaism index: a replacement for the collapsing date

Status: **rules and pass/fail criteria fixed 5 December 2026, committed before the index was computed on any data.** Simon approved replacing the headline statistic in the project chat on 5 December 2026, after the pilot ([pilot-results.md](pilot-results.md)) showed that the 2 December linguistic date collapses on the full channel. The code is `src/archaism/index.py` (`archaism index`); its docstring carries the same rules. This file adds to [pilot-plan.md](pilot-plan.md); it does not edit or reinterpret any 2 December criterion or result, which stand as recorded.

## Why the old statistic collapsed, in one paragraph

Each model gives every character a **surprisal**: how surprised the model is to see that character next, measured in bits. One bit is the surprise of a fair coin landing heads; ten bits is the surprise of something with a 1-in-1,024 chance. The old date turned surprisals into era weights with the rule "weight = 2 to the power of minus the total surprisal". Over a 300-character chunk the Mid-Tang model is typically 200 or 300 bits less surprised than the classical model. 2 to the power of −200 is a number with sixty zeros after the decimal point, so the losing era gets effectively no weight at all. Every chunk is pushed to exactly one era, and the median of many chunks saying "800" is 800. The signal was there; the exponent flattened it.

## The new measure, step by step

The fix is to stop exponentiating. Everything below is subtraction, averaging and one division.

**Step 1. The lean of a chunk.** Take the average surprisal per character under the Mid-Tang model, and subtract the average surprisal per character under the classical model. Call the result the chunk's **lean**, in bits per character.

- If the classical model is the less surprised of the two, the lean is positive: the chunk "sounds classical".
- If the Mid-Tang model is the less surprised, the lean is negative: it "sounds Tang".

Example: a chunk scores 9.2 bits per character under Mid-Tang and 8.9 under classical. Its lean is 9.2 − 8.9 = +0.3. This is exactly the number the blind test's decision rule already used (pilot-plan.md, "Decision rule"), and that test got 21 of 26 right, so we already know this quantity carries the signal.

Why this does not collapse: a difference of two averages stays on an ordinary scale. A chunk that is slightly more classical gets a slightly larger lean, not a jump from 800 to −200.

Why only two of the four era models: the question is "Tang or older?", and the blind test already fixed the comparison as Mid-Tang against classical (Simon's decision, 2 December). The two middle eras would add a second question (which older period?) that this measure does not try to answer.

**Step 2. The lean of a piece.** Average the leans of the piece's chunks, giving each chunk weight in proportion to how many unmasked characters it has. That is the same as adding up all the bit differences in the piece and dividing by its number of characters. A 300-character chunk counts twice as much as a 150-character one.

**Step 3. A ruler, so the number means something.** "0.4 bits per character" means nothing to a reader. So the pilot's own held-out texts, which were never used in training, become the two ends of a ruler:

- **T**, the Tang end: the lean of 大唐新語 (the held-out Mid-Tang text).
- **C**, the classical end: the average of the leans of 孟子 正文 and 鹽鐵論 (the two held-out classical texts, each counted once).
- **D = C − T**, the length of the ruler.

**Step 4. The archaism index of a piece.**

  AI = (lean of the piece − T) ÷ D

So AI = 0 means "reads like the held-out Tang text", AI = 1 means "reads like the held-out classical texts", and AI = 0.5 means halfway between. Values below 0 or above 1 are allowed (a piece can sound more Tang than 大唐新語).

Worked example: suppose T = −0.9 and C = +1.1, so D = 2.0. A piece with lean +0.3 has AI = (0.3 − (−0.9)) ÷ 2.0 = 1.2 ÷ 2.0 = 0.6: it sits 60% of the way from the Tang end to the classical end.

Each masking level (k = 12, 8, 6) and each model variant gets its own ruler from its own models. That matters for criterion 3 below: stricter masking changes the models, and the ruler changes with them, so the k = 6 and k = 12 gaps are measured in comparable units.

**Step 5. The gap against same-genre contemporaries.** Exactly the procedure fixed on 2 December, with AI in place of the date:

- Only pieces in the five shared genres (書, 序, 記, 碑誌, 表狀).
- For each genre, the **reference** is the median AI of 陸贄's and 權德輿's pieces in that genre.
- A piece's **gap** is its AI minus its genre's reference.
- An author's gap is the **median** of their piece gaps. (The median is the middle value when the numbers are sorted, so a few odd pieces cannot drag it.)

One thing turns round: **positive now means older** (the 2 December date gap was negative for older).

**Step 6. How sure are we? The bootstrap.** Also unchanged from 2 December. Pretend the pieces we have are the whole population and draw a new set of the same size from them at random, with replacement (some pieces drawn twice, some not at all), separately for each author. Recompute the references and the gaps. Do this 1,000 times. The middle 95% of the 1,000 gaps is the **95% interval**. If the whole interval is above zero, the result does not depend on a lucky handful of pieces. Seed 20261202. The ruler is held fixed during the bootstrap: it is the unit of measurement, and criterion 1′ checks it separately.

## Pass and fail criteria, fixed now

Main result: full channel, k = 8, main (equal-size) models, as on 2 December. The primes mark the new versions of the 2 December criteria with the same numbers.

| # | Criterion | Exact rule |
|---|---|---|
| 1 | Sanity check | Unchanged; **already passed** on 2 December (Spearman 0.89). |
| 1′ | The ruler works | D is positive, and the rank correlation (Spearman) between the actual dates and the AI of the five held-out texts (孟子, 鹽鐵論, 潛夫論, 顏氏家訓, 大唐新語) is −0.8 or lower, i.e. older texts get higher AI. Same threshold as criterion 1. |
| 2′ | 韓愈 and 柳宗元 read older than parallel prose within genre | For each of them separately: gap at least **0.30** and the 95% interval entirely above 0. |
| 3′ | The gap is not quotation | The combined 韓愈+柳宗元 gap is positive at k = 12, and the gap at k = 6 is at least half of it. |
| 4′ | Within-author contrast | The median AI of 韓愈's 書 and 序 pieces is higher than that of his 表狀 pieces (point estimate; interval reported), the same form as criterion 4. |
| 5 | Blind test | Unchanged; **already passed** on 2 December (21 of 26, obscure 12 of 15). Not re-run. |

**Why 0.30.** The old margin was "at least one era step", 300 years, out of the 1,000 years between the classical representative year (−200) and the Mid-Tang one (800). 300 ÷ 1,000 = 0.30 of the classical-to-Tang distance. The new margin is the same share of the new ruler. It was carried over by that arithmetic, not chosen by looking at numbers.

**Overall.** The pilot is "encouraging" on the new measure if 1, 1′, 2′, 3′, 4′ and 5 all hold. Function-word and content channels, and the no_liu and full-size variants, are reported with no criteria attached, as on 2 December. A per-author, per-genre table of mean AI is also written, as description only.

## What was already seen before these rules were fixed (read this before trusting the pilot numbers)

This is not a clean pre-registration for the pilot data, and it should not be presented as one. The 2 December results already included an exploratory table of exactly this lean, averaged by author and genre (pilot-results.md, "Exploratory: lean per character, by genre"), and the blind test used the same quantity. So the direction of criterion 2′ on the pilot data was largely foreseeable when these rules were written. What was **not** computed before this commit: the ruler (T, C, D), any piece-level AI, any median gap, any bootstrap interval, or anything at k = 12 or 6 on this scale. Whether 韓愈 and 柳宗元 clear the 0.30 margin was not known.

The honest status is therefore: on the pilot data, the index is a fixed rule applied once, informed by an earlier look. The evidential weight sits with the **confirmatory run** below, which applies the identical code, unchanged, to retrained models, and (if Simon agrees) to two 古文 authors nobody has scored yet.

## The confirmatory run (prepared 5 December 2026, to run on Simon's machine)

What changes from the pilot, all fixed now:

1. **CBDB dating.** Texts get Tier A dates from CBDB, which this cloud environment cannot reach. This moves the masking cut-off for the Tang test texts from 618 to 780 (more Tang-era reuse masked) and lets more texts into the Mid-Tang training pool.
2. **The extended variant table** (`config/variants.tsv` version 1, 5 December 2026), so edition spelling cannot fake a date signal.
3. **Everything retrained and rescored from scratch** at k = 12, 8 and 6, main models plus no_liu and full, results written to `results/confirm/` so the pilot tables stay as they are.
4. **Two fresh 古文 authors (proposed, awaiting Simon):** 李翱 (李文公集, KR4c0055, SBCK) and 皇甫湜 (皇甫持正集, KR4c0054, SBCK). Both are on the movement list fixed on 30 November, so they were never in any training set, and neither has been scored or read for this project. They are added as test texts in `config/confirmatory.toml` and are not scored in the cloud.

Criteria for the confirmatory run: 1, 1′, 2′, 3′ and 4′ exactly as above, plus

| # | Criterion | Exact rule |
|---|---|---|
| 6′ | Out-of-sample: the movement, not just two men | With 李翱's and 皇甫湜's pieces pooled (皇甫湜 alone is small, about 22,000 characters), the pooled gap is positive and its 95% interval lies entirely above 0. Each author's own gap is reported. |

Criterion 5 (blind test) is not re-run: its key is public now, and the extended variant table changes the passages' text, so their committed hashes no longer apply.

The step-by-step commands are in [confirmatory-run.md](confirmatory-run.md).
