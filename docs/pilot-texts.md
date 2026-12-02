# Pilot text list

Status: **accepted by Simon on 2 December 2026** (proposed 30 November). The list is now fixed. The machine-readable version is [`config/pilot.toml`](../config/pilot.toml); change both together. Once scoring starts (pilot-plan.md step 4) the list is frozen except to record results.

The design agreed in the project chat on 30 November: **the data side is wide, the test side is narrow.** Era models learn from as much dated material as each era has, including non-archaizing writing (筆記, Buddhist translations, administrative and legal texts, histories), so that a Tang text is judged against how people actually wrote in an era and not only against its canonical style. The texts being tested stay few and clean, because each one has to be securely dated, stripped of quotation and leak-checked.

All Kanripo IDs below were checked against KR-Catalog on 30 November 2026. "SBCK" means the 四部叢刊 witness was used; "WYG" means 四庫全書 文淵閣本.

## 1. Test texts (held out of every era model)

| Group | Author | Kanripo text | Witness | Notes |
|---|---|---|---|---|
| 古文 | 韓愈 | KR4c0044 朱文公校昌黎先生文集, juan 1 to 40 | SBCK | 朱熹's 考異 notes stripped; 外集, 遺文 and 附錄 left out (weaker attribution, or other people's writing) |
| 古文 | 柳宗元 | KR4c0049 增廣註釋音辯唐柳先生集 | SBCK | Commentary stripped; 外集 and 附錄 left out |
| 古文 precursor | 獨孤及 | KR4c0034 毘陵集 | SBCK | Compiled by 梁肅. **梁肅 has no collection of his own in Kanripo** (only two Buddhist pieces), so he drops out as a test author |
| 駢文 | 陸贄 | KR4c0039 唐陸宣公集 | SBCK | Mostly 制誥 and 奏議 |
| 駢文 | 權德輿 | KR4c0041 權載之文集 | SBCK | |
| 駢文, later | 李商隱 | KR4c0076 李義山文集箋註 | WYG | The SBCK branch in Kanripo is incomplete (60% of juan files empty), so the 四庫 text is used and the Qing 箋註 stripped. Edition differs from the others: see section 4 |
| Plain style | 白居易 | KR4c0069 白氏文集 | SBCK | |
| Plain style | 元稹 | KR4c0068 元氏長慶集 | SBCK | The catalog misspells the author 元禛 |
| Vernacular-leaning control | 李肇 | KR3l0006 唐國史補 | WYG | 筆記, about 820 |
| Vernacular-leaning control | 趙璘 | KR3l0008 因話錄 | WYG | 筆記, mid-9th century |

**Genres compared:** 書, 序, 記, 碑誌, 表狀 (pilot-plan.md step 3). On the pilot sample the genre tagger finds, for example, 韓愈: 49 書, 34 序, 7 記, 69 碑誌, 47 表狀; 柳宗元: 58 書, 57 序, 39 記, 51 碑誌, 77 表狀. 陸贄 has almost nothing outside 表狀 and 制誥, so he contributes to the 表狀 comparison only.

**Sanity-check texts** (pilot-plan.md step 2), also held out: 孟子 (KR1h0001) and 鹽鐵論 (KR3a0006) for the classical era, 潛夫論 (KR3a0010), 顏氏家訓 (KR3j0014), 大唐新語 (KR3l0004).

## 2. Era models (wide)

Each era trains on every Tier A text whose whole date range falls inside the era window, plus (proposed) Tier B texts inside the window, plus the named anchors below; minus all test texts, disputed texts and, for the Mid-Tang model, the 古文 movement. Every era is then cut to the same number of characters, several times with different random draws, with no single Kanripo division (經, 史, 子, 集, 道藏, 佛藏) allowed more than half of an era.

| Era | Window | Rep. year (proposed) | Named anchors, beyond the automatic selection |
|---|---|---|---|
| Classical (Warring States and Western Han, merged 2 December 2026 at Simon's decision) | −475 to 8 | −200 | 論語, 左傳, 荀子, 韓非子, 國語, 史記, 新書 (賈誼), 淮南子, 說苑, 新序; plus composite texts now dated inside the window (莊子, 老子, 禮記, 公羊, 穀梁, 孝經, 戰國策, 管子, 晏子春秋) |
| Eastern Han to Jin | 25 to 420 | 200 | 漢書, 論衡, 三國志, 風俗通義; Eastern Han Buddhist translations 道行般若經 (支婁迦讖), 安般守意經 (安世高), 修行本起經, 中本起經 |
| Southern and Northern Dynasties | 420 to 589 | 500 | 世說新語, 洛陽伽藍記, 齊民要術, 水經注, 高僧傳 |
| Mid-Tang contemporaries | 750 to 850 | 800 | 通典 (杜佑, administrative), 元和郡縣志 (李吉甫), 封氏聞見記, 次柳氏舊聞, 劉賓客嘉話錄 (筆記), 會昌一品集 (李德裕), 劉賓客文集 (劉禹錫) |

Why these. Non-archaizing material anchors each era: the Buddhist translations and 論衡 for Eastern Han, 世說新語 and 齊民要術 for the Southern and Northern Dynasties, 通典 and the 筆記 for Mid-Tang. Commentary inside these editions (顏師古 on 漢書, 裴松之 on 三國志, 劉孝標 on 世說新語) is stripped, so it does not pull them later.

**The 古文 movement list** (fixed before scoring, pilot rule 7), whose works never train the Mid-Tang model: 蕭穎士, 李華, 元結, 賈至, 獨孤及, 梁肅, 柳冕 (precursors); 韓愈, 柳宗元 (core); 李翱, 皇甫湜, 李漢, 樊宗師, 沈亞之, 孫樵, 劉蛻, 歐陽詹, 李觀 (followers).

## 3. Decisions (all settled 2 December 2026)

1. **The lists above are accepted as proposed.** 劉禹錫 (柳宗元's closest friend, who corresponded with 韓愈) stays in the Mid-Tang model, and one robustness run trains the Mid-Tang model without him (KR4c0051).
2. ~~Who picks the blind pairs.~~ **Decided 2 December 2026:** Claude picks them. Because the person picking also runs the models, the pairs were drawn by a mechanical rule with a fixed seed (src/archaism/blind.py) before any model was trained, and committed as hashes (pilot/blind_test.sha256). 26 pairs: 11 famous, 15 obscure; pass bar 18 of 26 (chance 3.8%).
3. **Tier B texts may train era models: decided yes, 2 December 2026.** The scoping report allowed Tier A only. Without Tier B there are no Buddhist translations in any era (translators are dated by dynasty, not life dates) and no undated 筆記, which is exactly the non-archaizing material the wide design wants. Tier B texts still have to fall wholly inside the era window.
4. **Representative years** for the weighted linguistic date: −200, 200, 500, 800 as in the column above (decided 2 December 2026).
6. **于 and 於 stay distinct** (not merged by the variant table), decided 2 December 2026.
7. **Leaked 8-character strings are masked in the training text only**, never in the test passages, decided 2 December 2026.
8. **The blind test compares the Mid-Tang model with the classical model** (the archaizer is the passage the Mid-Tang model finds more surprising relative to the classical one), decided 2 December 2026.
9. **Equal training sizes for the main result**, plus one robustness run with each era model trained on all its available text, decided 2 December 2026.
5. ~~Accept a smaller training budget.~~ **Superseded 2 December 2026** by merging Warring States and Western Han: the classical era now has 2.1 million characters, and the budget (1.33 million) is set by the Mid-Tang era. Original note: **Accept a smaller training budget.** The report hoped for 1.5 to 2 million characters per era. The Warring States era cannot supply that once disputed and composite texts (莊子, 管子, 戰國策, 周禮) are excluded: on the pilot sample it gave about 430,000 characters, and on all of Kanripo about 650,000 (see [pipeline.md](pipeline.md)). Options: (a) accept the smaller equal budget for all eras; (b) admit the composite texts to the Warring States model as Tier B and say so; (c) drop the Warring States model from the pilot and start at Western Han. Proposed: (a) for the pilot, (b) as a robustness check. The Mid-Tang era is also thin (1.3 million characters from 22 texts before CBDB linking).

## 4. Things that could bias the comparison, and what is done about them

- **Edition orthography.** Most test texts are SBCK and most Han anchors are 四庫. The two traditions write the same word with different glyphs (旣/既, 爲/為, 巳 for 已, 丗 for 世), and an n-gram model would read that as a date signal. A versioned variant table and merge classes ([config/variants.tsv](../config/variants.tsv), [config/merge_classes.tsv](../config/merge_classes.tsv)) normalise them, and `archaism orthography-report` lists remaining characters whose frequency differs sharply between witnesses. **The table is a first version and must be extended before scoring**; this is the most important cleaning task left.
- **李商隱 from 四庫.** His text comes from another edition than his group's other members. Report 李商隱 separately.
- **Official formulae.** Tang 表狀 share long official titles and formulae with Tang administrative texts (同中書門下平章事, 上柱國賜紫金魚袋, 建中元年正月五日制). The leak check found about 2,000 such 8-character overlaps on the pilot sample. Decided (2 December 2026): mask exactly the overlapping strings in the training text, which removes about 1% of it and leaves the test passages untouched (config `leak.mask_in_training`). See [pipeline.md](pipeline.md).
