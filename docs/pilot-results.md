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
- **Blind-test details are withheld.** Per-pair calls, the answer key and the attribution lists stay out of the repository until it is decided whether a human reader does the round first. On the archaizer passages, function-word positions pushed toward the classical model (+1,280 bits in total) while content positions pulled toward Mid-Tang (−4,565 bits): the model recognised them by grammar, not by vocabulary. The characters most often in the top ten were 而, 也, 之, 其, 矣, 焉 and 于.
