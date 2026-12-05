# Pilot results: Tang 古文 versus parallel prose

Scored 2 December 2026, under the rules committed before any model was trained ([pilot-plan.md](pilot-plan.md), "Scoring rules fixed before scoring", commit da9ad76). Tables are in [`results/`](../results/) (numbers only, no text). This file records results; it does not change any criterion.

## Verdict under the fixed rules

| # | Criterion | Main (full channel, k = 8) | Function-word channel |
|---|---|---|---|
| 1 | Sanity check | **Pass**: Spearman 0.89, every held-out text in its true era or a neighbour | (run on full channel only) |
| 2 | 韓愈 and 柳宗元 older than parallel prose by at least 300 years, interval below zero | **Fail**: gap 0 for every author | **Pass**: 韓愈 −322 [−500, −159], 柳宗元 −455 [−520, −20] |
| 3 | Gap shrinks by less than half from k = 12 to k = 6 | **Fail** (no gap to shrink) | **Pass**: −415 at k = 12, −490 at k = 6 |
| 4 | 韓愈's 書 and 序 older than his 表狀 | **Pass** on the point estimate (−413), but the interval reaches zero | **Pass**: −989 [−998, −958] |
| 5 | Blind test: 18 of 26, obscure pairs at least 10 of 15 | **Pass**: 21 of 26 (chance 0.12%); famous 9 of 11, obscure 12 of 15 | |

So the pilot is **not "encouraging" on the main channel as the criteria were written**: criteria 2 and 3 fail. The reason is a flaw in the fixed statistic, not an absence of signal, and that distinction matters for what comes next (below). Nothing was re-run or re-defined after seeing these numbers.

## What happened, step by step

**Why the main gap is exactly zero.** Every chunk gets a linguistic date from Bayes weights, w ∝ 2^(−surprisal). The report warned that on long texts these weights become extreme, and proposed 300-character chunks as the fix. It is not enough. On Tang text the Mid-Tang model beats the classical one by about 0.6 to 1.3 bits per character, so over 300 characters it wins by roughly 180 to 400 bits, and 2^(−180) is effectively zero. Almost every chunk therefore gets a date of exactly 800 or, less often, exactly −200, with little in between. A piece's date is the median of its chunks, and when most chunks say 800 the median is 800 for nearly every piece, archaizer or not. Every gap becomes 800 − 800 = 0.

**The signal is there underneath.** The share of chunks that come out older than 650: 韓愈 23%, 柳宗元 23%, against 陸贄 9%, 白居易 7%, 元稹 6%, 獨孤及 4%, 權德輿 1%. The mean chunk date: 韓愈 581, 柳宗元 598, against 陸贄 707, 元稹 749, 白居易 760, 權德輿 792. The blind test, which uses the per-character difference directly instead of dates, gets 21 of 26 right.

**The function-word channel avoids the collapse** because placeholder text gives much smaller per-character differences, so the weights are less extreme and piece medians can move. There the archaizers come out three to five centuries older than parallel prose in the same genre, the gap survives the strictest masking (it grows from k = 12 to k = 6, so it is not quotation), and it survives dropping 劉禹錫 from the Mid-Tang model (韓愈 −475, 柳宗元 −449).

## Exploratory: lean per character, by genre (not a pre-fixed statistic)

Bits per character by which the Mid-Tang model beats the classical model (k = 8, full channel, seeds averaged). **Lower means the text leans older.** Number of chunks in brackets.

| Author | 書 | 序 | 記 | 碑誌 | 表狀 |
|---|---|---|---|---|---|
| 韓愈 | 0.03 (71) | 0.12 (46) | 0.39 (9) | 0.72 (137) | 1.30 (67) |
| 柳宗元 | 0.09 (109) | 0.17 (62) | 0.48 (54) | 0.64 (88) | 1.45 (91) |
| 獨孤及 | 0.48 (5) | 0.73 (56) | 0.62 (11) | 1.27 (89) | 1.17 (35) |
| 陸贄 | 0.70 (30) | | | 0.39 (8) | 0.61 (210) |
| 權德輿 | 0.71 (24) | 0.83 (99) | 0.81 (20) | 1.11 (201) | 1.98 (127) |
| 李商隱 (四庫) | 1.04 (35) | 0.82 (19) | | | 1.30 (72) |
| 白居易 | 1.00 (68) | 1.25 (19) | 1.24 (32) | 1.29 (31) | 1.54 (94) |
| 元稹 | 0.77 (36) | 1.20 (7) | 1.34 (3) | 0.79 (36) | 1.33 (94) |

Read across a column: in 書, 序 and 記, the genres where 古文 was a choice, 韓愈 and 柳宗元 are far closer to the classical model than anyone else. Read along 韓愈's row: his letters are almost indistinguishable from classical prose by this measure, his memorials to the throne are as Tang as 權德輿's. In 表狀, 陸贄 reads older than both archaizers. That is the register risk the plan named: 陸贄's 奏議 lean classical in their own way, and a measure of "how classical" cannot by itself tell imitation from register.

## Robustness

- **Without 劉禹錫 in the Mid-Tang model** (budget 771,570): function channel 韓愈 −475, 柳宗元 −449; full channel still collapses to 0. The result does not depend on him.
- **Full-size models** (classical 2.1M, Eastern Han–Jin 5.7M, Southern and Northern Dynasties 7.2M, Mid-Tang 0.97M characters): function channel 韓愈 −280, 柳宗元 −347, but 陸贄 also moves to −241, and the gap for 韓愈 falls below the 300-year margin. Unequal sizes change the picture, which is the reason equal sizes were chosen; it is also a warning that the function-channel gap is sensitive to the models.
- **Training budget.** The equal budget is 969,106 characters at k = 8, below the report's hoped-for million, because Mid-Tang cannot supply more without breaking the 50% cap on one Kanripo division (see pilot-plan.md).

## Caveats

- **Sanity check, narrowly.** It passes, but 潛夫論 (actual about 126) reads classical and 顏氏家訓 (about 571) reads Mid-Tang. Both are allowed by the rule (neighbouring era). The first is plausibly 王符's own classicising style.
- **Orthography.** Among the characters that gave blind passages away is 䇿, a variant of 策 that the variant table does not yet merge. Edition orthography can still leak a date signal; extending `config/variants.tsv` remains the main cleaning task before scale-up.
- **No CBDB.** All dates are catalog dates (Tier B at best), since CBDB cannot be reached from the cloud environment.
- **Blind-test attribution.** On the archaizer passages, function-word positions pushed toward the classical model (+1,280 bits in total) while content positions pulled toward Mid-Tang (−4,565 bits): the model recognised them by grammar, not by vocabulary. The characters most often in the top ten were 而, 也, 之, 其, 矣, 焉 and 于.

## Blind test: reader round and answer key (added 2 December 2026)

At Simon's request a separate Claude session acted as the reader. It saw only the passages, never the pairs file or the key, and committed its picks before the key was opened ([pilot/reader-picks.md](../pilot/reader-picks.md)). The key and pairs file are now committed in [`pilot/`](../pilot/), and both match the hashes committed before any model was trained (`sha256sum -c pilot/blind_test.sha256`).

**The reader got 26 of 26, but mostly by memory.** It recognised 22 of the 26 archaizer pieces by name and judged only 4 from style. All 4 style picks were right. The model got 18 of the 22 recognised pairs and 3 of the 4 style pairs. So the reader round is not a fair human baseline. It is a memorisation result: a reader steeped in the canon knows these texts, including the pieces that count as "obscure" here.

Two consequences for the design:

- **"Obscure" is not obscure enough.** Obscure was defined as absent from three teaching anthologies and from 唐宋八大家文鈔. The reader still recognised nearly every obscure piece. The model has no access to titles and is trained without the movement's texts, so this matters for the human baseline and not for the model's score. But a future human round needs passages from minor authors.
- **Self-naming slipped through.** The exclusion list in `src/archaism/blind.py` caught full names (韓愈, 退之) but not a bare 愈. The reader used it in pairs 13 and 22. This does not help the n-gram model, but the list should include single-character given names next time.

Model calls per pair. The score is the mean per-character surprisal under Mid-Tang minus classical, in bits, for passages A and B; the larger is called the archaizer.

| Pair | Stratum | Genre | Archaizer | Model call | Correct | Score A / B |
|---|---|---|---|---|---|---|
| 1 | famous | 書 | A | A | yes | +0.07 / -0.66 |
| 2 | famous | 序 | A | A | yes | -0.09 / -1.01 |
| 3 | famous | 記 | B | A | **no** | -0.42 / -0.61 |
| 4 | famous | 碑誌 | B | B | yes | -1.89 / -0.07 |
| 5 | famous | 書 | B | B | yes | -0.89 / +0.13 |
| 6 | famous | 序 | A | A | yes | -0.18 / -0.44 |
| 7 | famous | 記 | B | B | yes | -1.04 / -0.21 |
| 8 | famous | 碑誌 | A | B | **no** | -0.82 / -0.56 |
| 9 | famous | 序 | B | B | yes | -0.73 / -0.44 |
| 10 | famous | 記 | B | B | yes | -1.05 / -0.07 |
| 11 | famous | 碑誌 | A | A | yes | -0.26 / -0.88 |
| 12 | obscure | 書 | A | A | yes | -0.13 / -1.56 |
| 13 | obscure | 序 | B | B | yes | -0.90 / -0.29 |
| 14 | obscure | 記 | B | B | yes | -0.97 / -0.37 |
| 15 | obscure | 碑誌 | B | B | yes | -1.22 / -0.79 |
| 16 | obscure | 表狀 | A | B | **no** | -1.35 / +0.34 |
| 17 | obscure | 書 | B | B | yes | -1.80 / -0.18 |
| 18 | obscure | 序 | B | B | yes | -1.01 / -0.12 |
| 19 | obscure | 記 | A | A | yes | -0.29 / -1.18 |
| 20 | obscure | 碑誌 | B | A | **no** | -0.37 / -0.64 |
| 21 | obscure | 表狀 | B | B | yes | -1.64 / -1.43 |
| 22 | obscure | 書 | A | A | yes | +0.32 / -0.29 |
| 23 | obscure | 序 | A | A | yes | -0.22 / -0.89 |
| 24 | obscure | 記 | B | B | yes | -1.37 / +0.14 |
| 25 | obscure | 碑誌 | B | A | **no** | -0.82 / -1.07 |
| 26 | obscure | 表狀 | A | A | yes | -0.66 / -1.09 |

## The archaism index on the pilot data (5 December 2026)

Computed once, with the rules and criteria committed beforehand ([archaism-index.md](archaism-index.md), commit a52e6b1), from the 2 December result tables; no model was retrained and nothing was changed after seeing these numbers. Read the section of that file on what had already been seen: this is a fixed rule applied once, not a blind test. Tables: `results/*/index_*.tsv` and [`results/index_summary.json`](../results/index_summary.json).

AI = 0 reads like the held-out Tang text (大唐新語), 1 like the held-out classical texts (孟子, 鹽鐵論). Gap = AI minus the same-genre median of 陸贄 and 權德輿; positive means older.

| # | Criterion | Result (full channel, k = 8, main) |
|---|---|---|
| 1′ | Ruler works | **Pass.** D = 1.88 bits per character; the five held-out texts come out in exact date order (Spearman −1.00): 孟子 1.06, 鹽鐵論 0.94, 潛夫論 0.80, 顏氏家訓 0.33, 大唐新語 0 |
| 2′ | Gap ≥ 0.30 and interval above 0, each archaizer | **Fail on the margin.** 韓愈 +0.27 [+0.20, +0.33], 柳宗元 +0.24 [+0.19, +0.29]. Both intervals are well clear of zero, but neither gap reaches 0.30 |
| 3′ | Survives masking | **Pass.** Combined gap +0.25 at k = 12, +0.24 at k = 6 (it barely moves) |
| 4′ | 韓愈's 書 and 序 above his 表狀 | **Pass.** +0.86 [+0.58, +1.05] |

So, as the criteria were written, the pilot is **still not "encouraging"**: 2′ fails, this time narrowly and only on the size margin. Unlike 2 December, the measure itself works: it does not collapse, it orders the held-out texts perfectly, and it puts the two archaizers about a quarter of the way from Tang towards classical beyond their parallel-prose contemporaries, a gap that survives the strictest masking.

**Where the gap comes from: mean AI by author and genre** (k = 8, full channel; thousands of characters in brackets; descriptive only, no criterion).

| Author | 書 | 序 | 記 | 碑誌 | 表狀 |
|---|---|---|---|---|---|
| 韓愈 | +0.59 (20k) | +0.50 (12k) | +0.36 (2k) | +0.18 (40k) | −0.00 (15k) |
| 柳宗元 | +0.53 (28k) | +0.49 (16k) | +0.32 (15k) | +0.23 (26k) | −0.12 (19k) |
| 獨孤及 | +0.30 (1k) | +0.24 (11k) | +0.26 (3k) | +0.07 (23k) | −0.02 (9k) |
| 陸贄 | +0.21 (9k) | | | +0.36 (2k) | +0.26 (60k) |
| 權德輿 | +0.24 (6k) | +0.17 (24k) | +0.13 (6k) | −0.01 (60k) | −0.47 (26k) |
| 李商隱 (四庫) | +0.02 (9k) | +0.13 (5k) | | | −0.10 (19k) |
| 白居易 | +0.13 (17k) | −0.07 (4k) | −0.07 (9k) | −0.11 (9k) | −0.26 (18k) |
| 元稹 | +0.23 (9k) | −0.04 (1k) | −0.09 (1k) | +0.15 (11k) | −0.13 (21k) |

Three things stand out. First, in the letters and prefaces 韓愈 and 柳宗元 sit about halfway between Tang and classical, well above everyone else; their 碑誌 and 表狀 pull the pooled gap down, and their 表狀 read as Tang as their contemporaries'. Second, in 書, 序 and 記 the precursor 獨孤及 sits between the archaizers and everyone else, which is what literary history would predict (in 碑誌 and 表狀 he does not stand out). Third, the reference is not one thing: 陸贄 reads older than both archaizers overall (his own gap is +0.47), mostly through his 奏議, while 權德輿, who supplies four fifths of the reference pieces, reads Tang. The verdict on 2′ therefore depends heavily on which parallel-prose writers form the reference, the register risk the plan named. None of this changes the fixed verdict above.

**Other channels and variants** (combined 韓愈+柳宗元 gap, k = 8): function-word channel +0.14 [+0.11, +0.22]; content channel +0.22 [+0.18, +0.27]; Mid-Tang without 劉禹錫 +0.23 [+0.19, +0.28]; full-size models +0.22 [+0.18, +0.27]. The gap is stable across all of them. On the function-word channel 陸贄 falls to +0.10, below both archaizers: his older sound is more in vocabulary than in grammar, theirs is in both.

One 白居易 piece has no unmasked characters and no genre; it has no AI and is outside the shared genres, so it affects nothing.
