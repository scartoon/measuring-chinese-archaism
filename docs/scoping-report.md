# Measuring Chinese Archaism: Scoping Report

2026-11-29 · Simon

> **Repository copy.** This is a Markdown snapshot of the scoping report (Claude Doc, revision 16, 29 November 2026), kept here so the reasoning travels with the code. The live document may have moved on. Two notes added for this copy: the caveat in section 1 that CNKI could only be searched indirectly is superseded by the "Chinese-database pass" subsection, which searched CNKI and Wanfang directly; and the pilot is worked out in more operational detail in [pilot-plan.md](pilot-plan.md). Citations are collected in [related-work.md](related-work.md).

The project looks open. Dating Classical Chinese by language, perplexity-based measures of classical register, and quantitative studies of imitation in Greek all exist, but I found nobody who treats the gap between a text's linguistic date and its real date as a measure of archaism across revival movements. The closest Chinese work is a BNU perplexity-ratio "elegance" index applied to 《申報》. The closest in question is Storey and Mimno's Greek author-similarity study. The one to check with directly is Schalmey's lexeme-based dating, aimed at forgeries. The method is a set of era language models compared on the same text (section 2). Its main safeguards are quotation masking with a sensitivity analysis and a relative gap measured against same-genre contemporaries, which defuses circularity (section 4). The recommended pilot is 韓愈 and 柳宗元 against parallel-prose contemporaries with equal-sized KenLM era models, plus the Old Text 尚書 as validation, in about three weekends (section 5). Kanripo plus CBDB is the data backbone. ctext forbids scraping, and 殆知閣 has no license or metadata (section 3).

## 1. Novelty check

Verdict: partly done in pieces, and the project as you framed it looks open. Every ingredient exists somewhere: dating Classical Chinese by language, perplexity as a measure of classical register, quantitative stylistics of Tang–Song 古文, and measuring imitation of older Greek. What I could not find, in English, Chinese or Japanese, is anyone who estimates a linguistic date for texts across two millennia and reads the gap between that date and the real date as a measure of archaism, compared across revival movements. That claim has two limits you should know about. I could search CNKI only indirectly (through web search of Chinese journal sites, aisixiang and similar; CNKI itself is not reachable from here), and the forward-citation databases (Semantic Scholar, Crossref) were blocked, so citation chasing relied on search engines and on reading reference lists. A ten-minute CNKI session on your side with the terms below would close most of that gap.

### What the closest work actually does

The nearest precedent in method is not Greek but Chinese: a Beijing Normal University paper, 基于预训练语言模型的汉语典雅度研究 (Yang Zhihui, Mo Kaijie, Hu Renfen), defines an "elegance" index as the ratio of a text's perplexity under an ancient-Chinese GPT-2 to its perplexity under a modern-Chinese GPT-2, and tracks it across about 1.16 million characters of 《申報》, 1872–1949. It finds a sharp drop after 1919, with political essays staying classical longer than commercial writing. That is exactly your perplexity-comparison machinery, but with two eras instead of many, applied to the classical/vernacular switch rather than to archaism within Classical Chinese. I could not confirm its venue.

The nearest precedent in question is the Greek work. Storey and Mimno, "Like Two Pis in a Pod: Author Similarity Across Time in the Ancient Greek Corpus" (Journal of Cultural Analytics, 2020), represent 92 Perseus authors by the relative frequencies of the 250 most frequent word forms and compare them with Jensen–Shannon divergence. Of the 100 most similar author pairs, 23 are at least four centuries apart (Aelius Aristides and Dio Chrysostom with Demosthenes and Plato; Arrian and Appian with Thucydides), against 2.6% for Icelandic and 0% for English. They measure similarity between authors, not a date, and the summary of their method I could read says nothing about removing quotations. The Leipzig dissertation is "Measuring Greekness: A novel computational methodology to analyze syntactical constructions and quantify the stylistic phenomenon of Attic oratory" (Universität Leipzig, 2017), which uses treebank syntax rather than vocabulary. Its author is very probably Eleni Bozia (a dblp record is keyed Bozia17 and Storey and Mimno cite her 2016 article on Atticism as a quantifiable phenomenon), but the catalog page I read did not show the name, so verify before citing.

On dating Chinese by language there are three lines. Tian and Kübler, "Period Classification in Chinese Historical Texts" (LaTeCH-CLfL 2021), classify 108 biji into four dynasties; a later paper hosted at GWU, "A Computational Approach for Dating Chinese Texts: Insights from the Biji Text", scales this to 249 biji (about 17 million characters, Tang to Qing) and reaches an average F1 of 62 with Ming and Qing hardest to separate. Tilman Schalmey (Trier) takes a different route in "Lexeme-based computational dating approaches for Literary Chinese Texts": he builds a diachronic word database from the first-attestation quotations in 漢語大詞典 and dates a text by the "temporal profile" of its words, explicitly aimed at forgery questions. Wei et al.'s DPLM (Information Processing & Management 62:1, 2025) is a time-aware BERT-style model for pre-Qin to Qing, evaluated on word-sense disambiguation, not dating. None of these looks at the gap between linguistic and actual date; all of them treat archaism as noise that makes dating harder. The GWU paper's finding that Ming and Qing blur together is, from your point of view, a hint that late imperial prose is archaizing heavily.

On the Tang–Song 古文 itself, both items you found are smaller than they sound. Van Hoey's thesis is a 2014 KU Leuven MA written in Dutch ("De guwen yundong 古文运动 tijdens de Tang en Song: Ideologische én stilistische vernieuwing?"). It runs most-frequent n-gram stylometry (dendrograms, PCA) over five groups: Tang and Song 古文 writers, 論語/孟子/莊子, 駢文 such as 文選 and 文心雕龍, and Buddhist sutras. Its abstract concludes that "not every guwen writer's style is as innovative as previously assumed" and that "It is Han Yu, Liu Zongyuan and Liang Su that are the major innovators." It does not date anything. The KAKEN project 16520213 is 唐宋古文の實用面に関する文体論的研究 (PI 東英寿, Kyushu, 2004–07). Its outputs are mostly single-author function-word studies of 歐陽脩, for example 「虚詞の使用から見た歐陽脩『五代史記』の文体の特色」 (中国文学論集 36, 2007), plus a 2007 talk 「唐宋古文における計量言語学的考察」. It is the work you should read on 虚詞 as a style marker, not a competitor.

The remaining items you listed are context, not competition. Wong and Lee's vernacularization study is in Digital Scholarship in the Humanities 34:1 (2019; your "2018" is its advance-access year). It tracks classifiers, demonstratives and copulae in 40 million characters of the Buddhist canon and finds the vernacular style spreading from about 150 CE and receding in the Northern Song, which it ties to editors polishing translations into a more literary style. That Song reversal is itself a small archaism result, and a useful anchor for you. Song and Lei, "Lexical bloom, syntactic retreat" (Corpus Linguistics and Linguistic Theory, 2025), measure lexical and syntactic entropy over 11 periods in about 25 million tokens and find lexical complexity rising while syntactic complexity falls; they do not date texts. Lüshi-1840 is real: arXiv 2610.16201, by Alex Liu, October 2026. It trains a 983M-parameter model on 12,262 books (1.28 billion characters) selected as written before 1840 and reports, in the abstract's words, that open collections "carry no publication dates and unreliable dynasty labels" and that a first corpus "dated by a common heuristic, in effect ended at 1644 while containing twentieth-century material." Its promised book list could save you weeks of dating work. Sturgeon's text-reuse papers (DSH 33:3, 2018; Journal of Chinese Literature and Culture 5:2, 2018) are the natural tool for quotation detection (section 4).

Finally, the Chinese-language searches (仿古 计量, 古文运动 语言模型, 文言 历时 困惑度, 拟古 语言 计量, 前后七子 计量, plus 桐城派 and 列子/偽古文尚書 with 计量) turned up qualitative literary history (for example 王涵 2024 on 「擬古」 exam compositions in 中南大学学报), NLP infrastructure (period-aware word segmentation, CCL 2025; punctuation models), and register classification of modern Chinese. I found no quantitative study of 前后七子 or 桐城派 prose, and no computational re-test of 閻若璩 or 楊伯峻. The linguistic arguments for 列子 and the Old Text 尚書 remain philological, which is what makes them good test cases.

### Chinese-database pass (29 Nov 2026)

Nothing found changes the verdict: the project still looks open. I ran the CNKI term list plus variants through Baidu Scholar and Google Scholar (Chinese and English) from Simon's browser. After Simon cleared CNKI's slider check, I ran the same terms on CNKI directly (overseas site, subject search). Once its slider was cleared too, I ran the same terms on Wanfang.

CNKI confirms the picture and adds nothing closer. 仿古文言 returns 8 records, the core of them the 谢序华 and 张文锦 papers below. The 2013 abstract states the thesis plainly: 文言 and 古白话 are separate branches, 文言 needs its own post-Han history, and Tang–Song 古文 subjects show new elements and more complex structures than the 左传. Most of the coordinator's term pairs (仿古/拟古 + 计量, 前后七子 + 计量, 桐城派 + 计量, 古文运动 + 语言模型, 古籍 + 断代 + 深度学习) return nothing or nothing relevant. 文言 + 困惑度 returns one 2020 text-generation paper. 典雅度 returns 冯胜利's register papers (中国语文 2010, 世界汉语教学 2006) on formal and 庄典 written style, a theory worth citing for what "classical register" means, but not the BNU index. 古文 + 语言模型 returns 63 records, all translation, NER, retrieval or LLM evaluation; the nearest is 魏钰婷's BUPT PhD (2025) on time-aware representations of 古诗文, which models diachronic word meaning rather than dating texts.

Two CNKI finds are worth adding as resources rather than competitors. 李斌、刘雪扬, 〈基于《汉语大词典》的汉语词汇历时演变计量研究〉, 《南京师大学报(社会科学版)》 2018, hand-tagged the era of over 800,000 citations under 300,000+ 汉语大词典 entries and fitted a survival curve for vocabulary across eras. That dated-citation table is exactly what a Schalmey-style lexical dating cross-check would need, so it is worth asking the Nanjing Normal group whether it can be shared. 黄甜甜, 〈论古书年代学中“同时资料”断代法的重要性〉, 《中国文献学研究》 2024, argues for dating ancient texts against securely dated contemporary material, which is the philological principle the era models put into numbers.

Wanfang adds four items, none of them computational. 柳士镇 〈从选择问句式看韩愈的仿古行文〉, 《长江学术》 2026(1), shows that 韩愈's choice questions follow Qin–Han usage: of the post-Han disjunctive connectives he uses only 为, never the colloquial 为是/为当/为复. That is a ready-made, hand-verified archaizing feature to check the pilot's attributions against. 赵鑫's MA thesis (上海外国语大学, 2016) samples object fronting across ten official histories from the Han on and treats its survival as archaizing imitation; it is the nearest thing to a corpus count of one archaic feature over two millennia of 文言. 罗军凤 〈现代语言学方法与中国古籍的辨伪与断代〉, 《西安交通大学学报(社会科学版)》 2017(3), reviews function-word dating from Karlgren's 左传 study through Dobson and Pines; it is a good Chinese-language citation for the tradition the era models extend. 郭爱涛's PhD on function words in the 《尚书孔传》 (扬州大学, 2013) covers the commentary that came with the Old Text chapters and could supply features for the step 6 validation. Searches for 前后七子, 桐城派, 拟古 or 仿古 with 计量, 古文运动 with 语言模型, and 典雅度 with 语言模型 returned nothing relevant.

The closest new item is Xie Xuhua's 仿古文言 programme. 谢序华, 《唐宋仿古文言句法》 (Beijing: Zhonghua shuju, 2011, per catalogue records), and 谢序华, 〈从唐宋古文与《左传》的比较看唐宋古文主语的发展——唐宋仿古文言与先秦文言句法比较研究〉, 《古汉语研究》 2013, compare Tang–Song 古文 syntax with the 左传 by hand and argue that imitation Classical Chinese has its own history. Related pieces: 谢序华、张振羽 on idioms in 《韩昌黎全集》 (《怀化学院学报》 2008); 谢序华 on why a post-Wei-Jin 文言史 is needed (same journal, 2012); 张文锦 on first-person pronouns in 唐宋仿古文言 (《科教导刊》 2015); 刁晏斌 〈关于文言史的几个问题〉 (《陕西师范大学学报》 2017); and 刁晏斌、刘兴忠 on 林纾's translations (《北京师范大学学报(社会科学版)》 2019), which notes features absent from both 唐宋仿古文言 and 桐城派古文. This is the qualitative hypothesis the project would quantify, not a competitor: no models, no dating, one movement. Cite it as the linguistic baseline and mine it for features to check (subject expression, pronouns).

One quantitative literary study: 张钊 〈论唐代复古文士革新文风文体的早期探索〉, 《北京师范大学学报(社会科学版)》 2026, tabulates the rate of 隔句对 (alternating-line parallel couplets) for nine early Tang 复古 writers. It is a hand-counted style ratio, not a linguistic date, but it gives an outside check on the pilot's 韩柳-versus-parallel-prose contrast.

On computational dating, two items to add. Li, Qin and Huangfu, "RoBERTa: An efficient dating method of ancient Chinese texts" (Chinese Lexical Semantics workshop, Springer, 2022) is a period classifier with no archaism angle as far as its listing shows. Zuoyu Tian, *Language Change in Ancient Chinese: A Computational Approach* (PhD, Indiana University, 2025, ProQuest 32121467) extends Tian & Kübler 2021; its preview mentions testing models on out-of-domain data, but the abstract is not open. It is the one item that could touch the gap measure, so it is worth getting through a library. Tian's earlier IU paper on dating 笔记 found that books written at dynasty boundaries or compiled across dynasties were misdated most, without reading that as archaism. Period-aware pretrained models (TFPLM 2026, a CCL 2025 segmentation paper with period embeddings) are infrastructure, not overlap.

On the validation texts, Chinese work on 《列子》 and 古文《尚书》 dating is philological: for example 刘禾 (《东北师大学报》 1980), 权光镐 (《山西大学学报》 2002, disputing 杨伯峻's linguistic dating of 《列子》), and 郑杰文 (2006) on 《墨子》's 《尚书》 quotations. No statistical or model-based dating of either text turned up, so the validation step is new too.

Terms with no relevant hits: 古文运动 + 语言模型; 前后七子 or 桐城派 + 计量 / 数字人文; 文言 + 困惑度; 典雅度 + 语言模型 (Baidu).

### How I would phrase the contribution

The novelty is not the method (perplexity comparison is standard and the 典雅度 paper already uses it on Chinese). It is turning dating error into the object of study: one scale on which 韓愈, 李夢陽 and 姚鼐 can be compared, with quotation removed and genre held fixed, validated on a known forgery. That is publishable in Digital Scholarship in the Humanities or Journal of Cultural Analytics if the validation works. The main risk to novelty is the Schalmey dissertation if it extends to measuring archaism; it is worth asking him directly.

### Draft email to Donald Sturgeon

Sturgeon is now Assistant Professor in Computer Science at Durham. The draft below is kept for the record. Simon emailed Sturgeon on 29 November 2026; the text actually sent may differ from this draft (see [open-items.md](open-items.md)).

> Subject: Prior work on measuring archaism in Literary Chinese?
>
> Dear Dr Sturgeon,
>
> I am an independent researcher (a software engineer who reads Classical Chinese) starting a project to measure archaism quantitatively. The idea is to train language models on securely dated texts from each period, estimate a "linguistic date" for each text, and treat the gap between that and its actual date as a measure of how successfully writers imitated older language, comparing the 古文 movement, the 前後七子 and 桐城派 within genre. Quotation would be removed first, using text-reuse detection along the lines of your work, and the Old Text 尚書 chapters would serve as a validation case.
>
> Before going further I want to make sure I am not duplicating existing work. I know of Storey and Mimno's Greek study, Tian and Kübler's biji dating, Schalmey's lexeme-based dating, and the BNU 典雅度 perplexity index, but none of these measures archaism across periods in this way. Do you know of anything closer, published or in progress, including in Chinese or Japanese?
>
> I would also be glad to hear whether ctext's parallel-passage data could be used for the quotation-removal step under its terms.
>
> With thanks and best wishes, Simon

## 2. The method, from high-school math

The whole method rests on one idea: a model of an era is a machine that assigns a probability to the next character, and a text "belongs" to the era whose machine is least surprised by it. Everything else is bookkeeping. I build it up in five steps with one made-up example; the numbers are invented to keep the arithmetic easy and say nothing about real Han or Tang usage.

### Step 1: a language model is a table of guesses

Imagine reading a text one character at a time and, before each character, guessing what comes next. A language model is a procedure that makes that guess as a probability for every possible next character. The crudest version ignores context and just counts: if 之 is 4% of all characters in our Han training texts, the Han model says the next character is 之 with probability 0.04. Better models look at the preceding characters (an "n-gram" model looks at the previous n−1 characters; a neural model looks much further back), but the output is always the same kind of thing: a probability between 0 and 1 for each candidate.

An era model is simply a language model trained only on texts from one era. Train one on Han texts, another on Tang texts, and so on, and you have a row of machines, each with the habits of its own period.

### Step 2: the toy example

Suppose our language has only four words, all function words, and two eras. The probabilities below are what each era model has learned (each row sums to 1).

| Era model | 之 | 也 | 焉 | 便 |
|---|---|---|---|---|
| "Han" | 0.40 | 0.30 | 0.20 | 0.10 |
| "Tang" | 0.40 | 0.20 | 0.10 | 0.30 |

The story behind the invented numbers: the "Tang" model uses the sentence-final particles 也 and 焉 less and the adverb 便 ("then, thereupon") more, which is the kind of drift a real study would look for. Now a four-word text arrives: 之 也 焉 之.

### Step 3: probability of the whole text

If each word is guessed in turn, the probability the model gives the whole text is the product of the individual probabilities (the same rule as for independent coin flips).

$$P_{\text{Han}} = 0.40 \times 0.30 \times 0.20 \times 0.40 = 0.0096$$

$$P_{\text{Tang}} = 0.40 \times 0.20 \times 0.10 \times 0.40 = 0.0032$$

The Han model finds this text three times as likely as the Tang model does. That ratio is already the core result. But products of many small numbers get absurdly tiny for a real text of thousands of characters, so we switch to logarithms.

### Step 4: surprisal and perplexity

Surprisal is the logarithm, base 2, of one over the probability. It measures "how surprised was the model" in bits.

$$\text{surprisal}(w) = \log_2 \frac{1}{P(w)} = -\log_2 P(w)$$

A certain event (probability 1) has surprisal 0. Probability 1/2 gives 1 bit, 1/4 gives 2 bits, 1/8 gives 3 bits: each halving of the probability adds one bit. Because the log of a product is the sum of the logs, the surprisal of a whole text is just the sum of the surprisals of its words, which keeps the numbers manageable.

| Word | Han: P | Han: bits | Tang: P | Tang: bits |
|---|---|---|---|---|
| 之 | 0.40 | 1.32 | 0.40 | 1.32 |
| 也 | 0.30 | 1.74 | 0.20 | 2.32 |
| 焉 | 0.20 | 2.32 | 0.10 | 3.32 |
| 之 | 0.40 | 1.32 | 0.40 | 1.32 |
| Total | 0.0096 | 6.70 | 0.0032 | 8.29 |
| Average per word |  | 1.68 |  | 2.07 |

Perplexity is 2 raised to the average surprisal. It translates the average back into an intuitive number: "the model was as uncertain as if it were choosing among this many equally likely words at each step."

$$\text{perplexity} = 2^{\,\text{average surprisal}}$$

Here the Han model's perplexity is 2^1.68 ≈ 3.2 and the Tang model's is 2^2.07 ≈ 4.2. Lower perplexity means a better fit, so the text reads as Han.

Two practical notes. First, if a model has never seen a word its probability is 0 and its surprisal is infinite; every real model therefore reserves a little probability for unseen things (called smoothing). This matters for us, because a vernacular word like aspectual 了 should be very surprising to a Han model, but not infinitely so. Second, absolute perplexity mostly measures how hard or how formulaic a text is, not its date: a liturgical text has low perplexity under every model. That is why the method never reads a single perplexity in isolation; it always compares several era models on the same text, so the text's own difficulty cancels out.

### Step 5: from perplexities to a linguistic date

The simplest linguistic date is the era whose model gives the lowest perplexity. That is coarse, so the usual refinement treats the era models as competing explanations and converts their probabilities into weights with Bayes' rule. If we start with no preference between eras, each era's weight is its text probability divided by the sum over all eras:

$$w_{\text{Han}} = \frac{0.0096}{0.0096 + 0.0032} = 0.75, \qquad w_{\text{Tang}} = 0.25$$

Give each era a representative year (say Han = 0 CE and Tang = 750 CE). The linguistic date is the weighted average: 0.75 × 0 + 0.25 × 750 ≈ 190 CE. With six or eight eras spread across two thousand years the same formula gives a date anywhere on the timeline, not just at the era midpoints.

There is one trap. On a long real text these weights become extreme (0.9999 versus 0.0001) because tiny per-character differences add up over thousands of characters, and the weighted average then collapses to a single era. The robust fix is to score the text in chunks of a few hundred characters, compute a date for each chunk, and report the median and spread across chunks. The spread is useful in itself: a text whose chunks scatter widely is either composite or heavily quoting, both of which we want to know.

The archaism gap is then the actual date minus the linguistic date. A Tang text (actual 800) with linguistic date 300 has a gap of +500 years: it reads 500 years older than it is. A negative gap means vernacular intrusion. A forgery that claims to be Zhou but has a linguistic date of 300 CE shows a large negative gap relative to its claimed date, which is exactly the Old Text 尚書 test.

One alternative deserves a mention so you can reject it knowingly. Instead of many era models you could train one model that takes a year as input (Wei et al.'s diachronic model is of this type, see section 1), or train a classifier that predicts the year directly. The era-model route is better for this project because it lets you ask why a text scored as it did: you can list which characters contributed most surprisal under the Tang model versus the Han model, and check whether the archaism lives in function words or in vocabulary (section 4).

## 3. Data assessment

Kanripo should be the backbone, CBDB the source of dates, and ctext and 殆知閣 secondary. Kanripo is the only candidate that combines an open license, per-text edition information and a machine-readable catalog naming each text's responsible person and dynasty. Figures marked "checked" I verified today; "approximate" ones are from memory and need confirming.

| Corpus | Size | License / terms | Date and author metadata | Reliability |
|---|---|---|---|---|
| [Kanripo](https://www.kanripo.org/api) (texts on GitHub, one repository per text) | 10,148 catalog entries (checked: 經 733, 史 581, 子 888, 集 1,374, 道 1,722, 佛 4,850) | CC BY-SA 4.0 for "content created by us" (checked); underlying texts are public-domain classics | Catalog gives title, responsible person with role (撰, 注, 編), dynasty, source edition (e.g. 四庫全書 文淵閣, 四部叢刊), and sometimes life dates (checked: 9,004 person entries carry a dynasty, only 2,725 carry dates) | Good for author and edition, coarse for date. Note that the `#+DATE` header in each text file is the digitization timestamp (2015), not a date of composition |
| [ctext](https://ctext.org/about.html) | Curated pre-Qin and Han core plus a large OCR "Wiki" of thousands of titles (approximate: tens of thousands of titles, billions of characters) | Scraping forbidden; the site says it will "intermittently intentionally return corrupted data" to scrapers. Bulk access is through a paid API subscription (checked) | Per-text source edition; dynasty and author in its library catalog; user-contributed metadata | Core texts excellent; Wiki OCR uneven. Do not scrape it, since silently corrupted data would poison the study |
| [殆知閣](https://github.com/garychowcmu/daizhigev20) (GitHub mirror) | About 2 GB of plain text in ten 藏 folders (checked) | No license stated (checked); provenance of the files undocumented | Folder category only; one file per book; no author, dynasty or edition fields | Low. Useful only as a cross-check or to fill gaps, never as a source of dates |
| [CBDB](https://cbdb.hsites.harvard.edu/download-cbdb-standalone-database) | 649,533 persons in release BJ 20260602 (checked) | Academic release CC BY-NC-SA 4.0, published about a year after the commercial branch; newer data under stricter no-derivatives terms (checked) | Birth and death years, CBDB "index year" when life dates are unknown, dynasty, alternate names (字, 號), offices, places, and a person-to-text table | Strong for Tang to Qing officials and literati; thin before Tang, which matters little since early authors are few and well known |

Three data facts shape the design. First, Kanripo usually holds several witnesses of a text (the 劉蛻 collection has both 四部叢刊 and 文淵閣 四庫), and 四庫 editions were edited in the Qianlong era, including politically motivated word changes and character normalisation. The edition is therefore part of the measurement, and you should prefer 四部叢刊 or other pre-Qing witnesses where Kanripo has them, recording which was used. Second, Kanripo dates people, not texts. For 別集 (individual collections, the 集部 別集類 categories) that is fine, because the person is the author; for compilations, commentaries and histories the listed person may be a later compiler, so those need hand rules. Third, the Lüshi-1840 author promises to release a cleaned and re-dated book list; once it appears it is a free second opinion on your dates.

Two further sources are worth adding even though you did not list them. CBETA's Buddhist canon has translator-dated texts, which Wong and Lee already exploited and which give the vernacular-leaning anchor you want. Excavated texts (郭店, 睡虎地, 馬王堆) are the only securely dated pre-Han and Qin–Han writing untouched by later editors, though they are small and their transcriptions carry their own conventions.

### Linking authors to CBDB life dates

The linking is mostly mechanical. Parse each Kanripo catalog entry's responsibility line, for example 「（唐）王績」 with role 撰, into a name and a dynasty. Query CBDB for persons with that name and dynasty, also searching the alternate-name table, because catalogs often use a 號 or 字. A single candidate gives a match outright. Several candidates are ranked by whether CBDB's person-to-text table lists the work, by overlap between the catalog's dates and CBDB's, and by office or place mentioned in the title. Each text then gets a date range: from age 20 to death if both life dates exist, ±20 years around the index year if only that exists, and the dynasty's span otherwise. Record which rule applied, so every downstream result can be restricted to texts dated by the stronger rules. The OpenQTS dataset for Tang poetry (Young, AACL 2026) did essentially this and assigned a period to 72% of poems, which is a realistic benchmark for coverage.

AI calls help in four places, and in each the model proposes while a rule or a person confirms. The first is ambiguous name matches: give the model the catalog entry and the two or three CBDB candidate records and ask which fits, a few hundred calls at most. The second is dating individual pieces inside a collection, from dated prefaces, colophons and titles such as 「元和十年」. The model finds the date phrase and a deterministic reign-year table converts it. The third is genre tagging of pieces that a title-suffix rule (書, 序, 記, 說, 論, 表, 狀, 碑, 墓誌銘, 祭文) cannot classify. The fourth is auditing: ask the model to flag catalog entries whose stated dynasty seems inconsistent with the text's content. Do not let a model assign a date from its own knowledge and store it as data. Its knowledge comes from the same traditional datings you are testing, and that reintroduces the circularity of section 4 through the back door.

## 4. Handling the methodological risks

The two risks you flagged as hardest, quotation and circularity, are both manageable, and the fix for circularity changes what the headline number should be. I take your five risks in turn and add two you did not list (edition effects and unequal training data), because either could fake a result.

### Quotations

Quotation has to be handled as three distinct layers, because they mean different things for archaism. Verbatim quotation (「詩云…」, 「子曰…」, or an unmarked lift of a whole clause) is borrowing, not imitation, and must be removed. Allusion and set phrases (典故, four-character tags like 「克己復禮」) sit in between: they are a genuine part of an archaizing style, but they should be counted separately so that "reads older" does not reduce to "alludes more". Free composition is what remains, and it is the real test of whether a writer could produce old-sounding language of their own.

The practical method is a mask built from text reuse, of the kind Sturgeon uses for early Chinese. Index every character n-gram of length k in all texts dated before the target text (rolling hashes or a suffix array; a few billion characters fit on one workstation). Then mark every span in the target that matches the index. For verbatim matches k = 8 is a safe start. Add a pass for explicit quotation formulas (「…曰」, 「…云」 after a book or person name) that removes the following clause even when the wording varies, since quoted texts were often cited from memory. Masked spans are dropped from scoring, not deleted, so the surrounding characters still have their context.

The key safeguard is a sensitivity analysis rather than one threshold: report every result with masking at k = 12, 8, 6 and 5. If 韓愈's archaism gap shrinks by a third as k falls and then stabilises, it is real. If it falls to zero, archaism was quotation all along, and that is itself a publishable finding. Apply the same mask to the training texts of the era models, so that a Han model is not partly a pre-Qin model through Han quotation of the classics.

### Circularity

The circularity worry has two forms, and only one is serious. The harmless form: the Han model is trained on the Han texts that 韓愈 imitated. That is not circular; it is the measurement. The question is precisely whether he lands closer to them than to his own contemporaries.

The serious form: if the Tang model includes 韓愈 and his followers, the Tang model itself becomes archaic, his distance from it shrinks, and the gap is underestimated. Worse, if Ming era models include the 前後七子, the Ming model looks Han-like and later comparisons are distorted. Three fixes work together. First, leave-author-out: never score an author with a model that saw their own works. Second, leave-movement-out: build each era's model without the members of the movement under study (a list you fix in advance from literary history, not from the results). Third, make the headline statistic a relative gap: a text's linguistic date minus the median linguistic date of its contemporaries in the same genre. Absolute dates are then a secondary output, which removes most of the remaining circularity, because any bias in an era model shifts the movement and its contemporaries together.

Anchoring eras on vernacular-leaning texts (biji, Buddhist translations, legal and administrative documents) is useful, but as a second reference frame, not a replacement. A model built only on those texts measures distance from documentary register, which mixes archaism with register. Run both frames and report both. Where they agree, the result is robust; where they differ, the difference tells you whether a writer was archaic or merely formal.

A last, quieter circularity: the traditional dates of some training texts rest partly on linguistic arguments. Exclude any text whose date is disputed on linguistic grounds (列子, the Old Text 尚書, 孔叢子, 關尹子 and similar) from training, and keep them only as test cases.

### Unreliable dating metadata

The remedy is to rank texts into tiers and train only on the top tier. Tier A is a single-author 別集 whose author has CBDB life dates, plus excavated texts. Tier B has the dynasty only. Tier C is compiled, anonymous or disputed work. Era models are trained on Tier A; Tier B and C texts are scored but never trained on. Each era model also gets a held-out set of Tier A texts, so that before any archaism claim you can show the models date ordinary texts correctly. That held-out accuracy is the number reviewers will ask for first.

### Genre

Compare within genre and, where possible, within author. Tag every piece by title suffix (書, 序, 記, 說, 論, 表, 狀, 碑, 墓誌銘, 祭文, 傳) and compute relative gaps only within the same genre and period. The strongest design available is the within-author contrast: 韓愈 wrote both 古文 pieces and official 表 and 狀 that keep more parallel conventions, so comparing his own genres holds the author constant. Parallelism itself (駢偶) should be measured separately as a formal feature, for example the share of adjacent clauses with equal length and matching function-word slots. Otherwise a 駢文-versus-古文 difference could appear as a date difference.

### Vocabulary versus grammar

Split the model into channels. A function-word channel replaces every character outside a fixed list of about 100 虛詞 (之 其 者 也 矣 焉 乎 哉 而 以 於 為 所 乃 則 既 便 將 把 是 底 了 著 這 那 and so on) with a placeholder, keeping sentence length and position. The model then sees only the grammatical skeleton, and a function-word linguistic date measures grammar. A content channel does the reverse. The full model is the third channel. If archaists match old vocabulary but their function words leak contemporary usage (便, 將 as disposal marker, copular 是), that is the most interesting possible finding, because it measures how far imitation reached. The KAKEN 虚詞 studies of 歐陽脩 give you hypotheses to start from. A part-of-speech channel using a Classical Chinese tagger (for example the Universal Dependencies Kanbun tools) can come later. Tagger errors are themselves period-dependent, so treat it as corroboration.

### Two risks you did not list

Edition and orthography effects come first. Editions normalise variant characters (於/于, 爲/為), and Qing editions alter taboo characters (玄 written 元 to avoid the Kangxi emperor's name). A model will happily learn an edition's habits and call them a period. Normalise characters to one standard before modelling, mask known taboo substitutions, and record the edition of every text.

Unequal training data comes second. Song and Qing have vastly more surviving text than Han, and a model trained on more data is less surprised by everything, so later eras would look "closer" to every text for purely statistical reasons. Train every era model on the same number of characters (subsample the large eras, repeat with several random subsamples), and use the same model type and settings for all of them.

## 5. The pilot

Your Tang option is the right first pilot, and I would keep it with two additions: a within-author contrast, and the Old Text 尚書 as a one-weekend validation. Tang is ideal because the movement's own programme gives a sharp, testable prediction. In 《答李翊書》 韓愈 says of his training 「非三代兩漢之書不敢觀」 ("I did not dare to read books other than those of the Three Dynasties and the two Han"), yet in the same letter insists 「惟陳言之務去」 ("my only concern was to rid myself of stale phrases"). Read as a hypothesis, which is my inference and not the letter's claim, this predicts language that sounds Han while quoting Han rarely. In the terms of section 4, that means an archaism gap that survives quotation masking almost intact. If the method cannot see that, it will not see subtler cases.

### Design

1. Era models (weekend 1). Build four or five character 5-gram models with KenLM, which trains in minutes on a CPU and is easy to inspect. Possible eras are Warring States (論語, 孟子, 莊子 inner chapters, 荀子, 韓非子, 左傳), Western Han (史記, 新書, 鹽鐵論, 淮南子), Eastern Han to Jin (論衡, 潛夫論, 三國志), Southern and Northern Dynasties (世說新語, 顏氏家訓, 洛陽伽藍記), and Mid-Tang contemporaries, built from Tang writers outside the movement plus Tang biji. Every era gets the same number of characters (roughly 1.5 to 2 million, set by the smallest era). Normalise characters, mask quotations at k = 8 in the training data too, and hold out one text per era.
2. Sanity check before anything else. Score the held-out texts. The method passes if each held-out text gets the right era or a neighbour, and if linguistic and actual dates rise together across them. Spearman rank correlation, which measures whether two orderings agree (1 means perfectly), should be at least 0.8.
3. Target set (weekend 2). From Kanripo's Tang 別集 take 韓愈 and 柳宗元, the precursors 獨孤及 and 梁肅, and parallel-prose contemporaries such as 陸贄 and 權德輿, with 李商隱's 駢文 as a later parallel-prose control. Add 白居易 and 元稹 as plain-style but non-movement prose, and two or three Tang biji as a vernacular-leaning control. Split collections into pieces, tag genre by title, and use the genres all groups share: 書, 序, 記, 碑誌, 表狀.
4. Score. Cut each piece into 300-character chunks. Score every chunk under every era model in three channels (full, function-word, content), at masking thresholds k = 12, 8, 6. Compute each chunk's linguistic date and the piece's median.
5. Compare. The main statistic is the relative gap: a piece's linguistic date minus the median for parallel-prose contemporaries in the same genre. Use a bootstrap for the uncertainty: resample pieces with replacement a thousand times, recompute the statistic each time, and take the middle 95% of the results as the interval.
6. Validation (weekend 3, optional). Train era models without any 尚書 text and score the 28 New Text chapters against the 25 Old Text chapters. 閻若璩's case was that the Old Text chapters were stitched together from quotations of the classics preserved in other books, so this test also shows why masking matters. Unmasked, the forgery should look old because it is built from old quotations. Masked, the connecting prose that remains should date far later than Western Zhou, plausibly to the Wei–Jin era of its appearance in the early 4th century.

### The blind pairwise test (Dar's round)

The sharpest version of the pilot is a blind test. Take two passages from the same period and genre, one by a writer reaching for an older style and one not. Can the model say which is doing the impression, and point to what gave it away? This turns "does archaism shift the linguistic date?" into a yes-or-no question with a hit rate. It also forces the method to explain itself, which a single dating curve never does.

Setup. Someone other than the person running the models (Dar, or you if someone else runs them) chooses 20 to 30 pairs. Each pair is from the same genre, within about 30 years, and at least 300 characters long after quotation masking. One side comes from a 古文 writer, the other from a parallel-prose or plain-style contemporary. The chooser writes the answer key to a file and shares only its fingerprint (for example a SHA-256 hash) before scoring. Afterwards anyone can check that the key was not changed. Quotations are masked before the scorer sees anything. Otherwise the model just catches the 韓愈 passage citing 孟子.

Decision rule, fixed in advance. For each passage compute the average per-character difference in surprisal between the contemporary (Mid-Tang) model and the Han model. A positive number means the Han model found the passage less surprising than the contemporary model did, so the passage leans old. The passage with the larger number is called the archaizer. No other judgement is allowed.

Scoring the hit rate. Guessing gets about half the pairs right, so the question is how many correct calls would be unlikely by luck. Think of each pair as a coin toss. With 20 pairs, the chance of 15 or more heads from a fair coin is about 2%, and for 14 or more it is about 6%. So 15 of 20 is the bar for "better than chance" at the usual 5% level. With 30 pairs the bar is 20 correct (probability about 4.9% by luck). These numbers come from the binomial distribution, which counts the ways of getting k heads in n tosses. A useful extra is to have a third person, who reads Classical Chinese but does not know the key, make the same calls. Then the machine is compared with a human reader as well as with chance.

Pointing to the giveaway. Perplexity alone cannot explain a call, but the per-character numbers behind it can. For each character, take its surprisal under the contemporary model minus its surprisal under the Han model. In the toy example of section 2, 焉 scores 3.32 − 2.32 = 1 bit toward Han, and 之 scores 0. Sort the characters, and the short n-grams around them, by this score, and show the top ten for each passage, highlighted in the text. Then add up the scores by channel: how much of the passage's lean toward Han comes from function-word positions, and how much from content words. This is the direct test of your worry that models only see imitable vocabulary. If the giveaways are mostly 虛詞 and constructions (者…也 judgements, sentence-final 矣 and 焉, 於 versus 于 after normalisation, the absence of 便 or disposal 將), the model is reading grammar. If they are mostly rare classical words, it is reading vocabulary, and that is worth knowing too. One caution: an n-gram model judges a character partly by its neighbours, so the attribution is attached to short spans rather than isolated characters, and the highlighted spans should be read that way.

The pairs the model gets wrong are the interesting ones. A non-archaizer called archaic shows what the model mistakes for archaism, probably allusion-heavy parallel prose. An archaizer it misses is a writer who fooled the machine, Dar's bonus round. The 古文尚書 is the historical version of that bonus: it fooled readers for some thirteen centuries until 閻若璩. Step 6 asks whether it fools the model once quotations are masked, and the same attribution lists will show which constructions in its connecting prose give it away.

### Recognition versus dating (Dar's memorization control)

A model that scores well on famous passages may only be recognizing them, not dating their language. Dar's way of putting it: it "recognized the mugshot." The control is to mix obscure passages into the blind set, half the pairs at least, with titles, authors and any internal names stripped. Good sources are minor Tang 別集 in Kanripo that are rarely anthologized, or pieces outside 《古文觀止》 and 《唐宋八大家文鈔》. Report the hit rate separately for famous and obscure pairs. If the model clears the bar on famous pairs but falls to chance on obscure ones, the pilot has failed, whatever the overall score.

This matters less for the models proposed here than for a large pretrained model, but it still matters. Two rules keep it honest.

First, every test passage is held out of training. That covers all blind-test passages, the targets in step 3 when they are scored, and all 尚書 text, both New and Old Text chapters. The check is mechanical: before scoring, confirm that no 8-character string of a test passage occurs in the era-model training data, apart from masked quotations. A small n-gram model trained only on the eras' texts cannot have memorized a passage it never saw.

Second, prefer models we train ourselves. Any pretrained LLM, including Classical Chinese ones such as DPLM or the Lüshi model, has very probably seen these texts. It has probably also seen the scholarly verdicts on them, for instance that the Old Text chapters are a forgery. Its "linguistic date" for a famous text may partly repeat that verdict. If an LLM is used at all, treat its results as contaminated, report them separately, and never use them as evidence for the main claims.

### What would count as encouraging

Write these criteria down before running step 4, so that the result cannot reshape them.

The pilot is encouraging if five things hold. The sanity check passes. 韓愈 and 柳宗元 read older than their parallel-prose contemporaries within the same genres, by a margin whose 95% interval excludes zero and amounts to at least one era step (roughly two to three centuries). The gap shrinks by less than half when masking goes from k = 12 to k = 6. The within-author contrast points the same way: 韓愈's 書 and 序 read older than his own 表狀. And the blind pairwise test clears its bar (15 of 20, or 20 of 30), with attribution lists a reader can check against the passages.

The function-word channel can go either way usefully. If it also shows the gap, imitation reached grammar. If the gap appears only in the content channel, imitation was lexical. Decide in advance that both outcomes count as findings, and report whichever occurs.

The pilot is discouraging, and worth stopping to rethink, in two cases. The first is if parallel-prose writers read as old as the 古文 writers. 駢文 is dense with classical allusion, so that would mean the model measures literary register and not imitation of a period. The second is if the gap vanishes under masking. Either outcome is informative, but either would mean redesigning before scaling to Song and Ming.

## Sources and verification status

Everything below was opened on 29 November 2026 unless marked otherwise. "Abstract only" means I could not read the full text, so claims about method details beyond the abstract are not verified.

| Work | What I could verify | Status |
|---|---|---|
| [Storey & Mimno 2020, "Like Two Pis in a Pod"](https://par.nsf.gov/servlets/purl/10224696), J. Cultural Analytics, DOI 10.22148/001c.13680 | Authors, corpus, 250-MFW features, 23-of-100 finding | Full text, partly |
| ["Measuring Greekness" (Leipzig diss. 2017)](https://www.katalog.fh-zwickau.de/Record/22-15-qucosa2-319358) | Title, degree, year | Author (probably Eleni Bozia) not shown; verify |
| [Van Hoey 2014, KU Leuven MA (Dutch)](https://thomasvanhoey.netlify.app/files/MA_sinology.pdf) | Title, corpus groups, method, abstract conclusions | Chapters 6–8 and bibliography unreadable in the served copy |
| [KAKEN 16520213, 東英寿 2004–07](https://kaken.nii.ac.jp/ja/grant/KAKENHI-PROJECT-16520213) | PI, title, publication list | Final report summary only |
| [Wong & Lee, DSH 34:1 (2019)](https://research.polyu.edu.hk/en/publications/vernacularization-in-medieval-chinese-a-quantitative-study-on-cla/), DOI 10.1093/llc/fqy012 | Title, corpus size, features, findings | Abstract only |
| [Song & Lei 2025, "Lexical bloom, syntactic retreat"](https://www.degruyterbrill.com/document/doi/10.1515/cllt-2024-0125/html), DOI 10.1515/cllt-2024-0125 | Measures, corpus, findings | Partly; journal name inferred from DOI |
| [Wei et al. 2025, DPLM](https://github.com/yuting-wei/DPLM), IP&M 62:1, DOI 10.1016/j.ipm.2024.103925 | Authors, venue, model type | No license on the code repository |
| [Schalmey, "Lexeme-based computational dating approaches for Literary Chinese Texts"](https://knowl-lingtrans.sciencesconf.org/350368/350368.pdf) | Author, method | Conference abstract; year and venue not shown |
| [Tian & Kübler 2021, "Period Classification in Chinese Historical Texts"](https://aclanthology.org/2021.latechclfl-1.19) | Venue, corpus, method | Abstract |
| ["A Computational Approach for Dating Chinese Texts: Insights from the Biji Text" (GWU-hosted PDF)](https://eall.columbian.gwu.edu/sites/g/files/zaxdzs6041/files/2026-04/19161.pdf) | Corpus, task, F1 62 | Authors and venue not visible in what I could read |
| [Lüshi-1840, arXiv 2610.16201 (Alex Liu, Oct 2026)](https://arxiv.org/abs/2610.16201) | ID exists; corpus size; quoted dating claims | Abstract only; which open collections it used is not stated there |
| [典雅度 (Yang, Mo, Hu, BNU)](https://ererdewubudesi.github.io/assets/pdf/Automatic_Measurement_of_Elegance_Based_on_Generative_Pre-trained_Language_Models.pdf) | Method, 申報 findings | Venue and year unconfirmed; copy may be partial |
| [Sturgeon 2018, DSH 33:3](https://durham-repository.worktribe.com/output/1327041/unsupervised-identification-of-text-reuse-in-early-chinese-literature) and [JCLC 5:2](https://durham-repository.worktribe.com/output/1292467/digital-approaches-to-text-reuse-in-the-early-chinese-corpus) | Titles, venues, DOIs | Metadata only |
| [王涵 2024, 論明清科舉後場的「擬古」文](https://zndxsk.csu.edu.cn/info/1181/4012.htm) | Qualitative, not quantitative | Read |
| [OpenQTS (Young, AACL 2026)](https://aclanthology.org/2026.aacl-long.64.pdf) | CBDB linking, 72% period coverage | Read |
| [Kanripo catalog](https://github.com/kanripo/KR-Catalog) | 10,148 entries, metadata fields, counted by script today | Checked |
| [CBDB licence](https://cbdb.hsites.harvard.edu/cbdb-data-licensing-terms) and [download page](https://cbdb.hsites.harvard.edu/download-cbdb-standalone-database) | 649,533 persons; CC BY-NC-SA 4.0 academic release | Checked |

Not verified from sources and stated from memory: ctext's total size, the existence of a CBDB person-to-text table, the Universal Dependencies Kanbun tagger, and the wording of 《答李翊書》. The quotations are well known, but check them against a named edition before citing. The Kanripo homepage says its server has been down since 5 February 2026 while the GitHub repositories remain available, and its API page carries a June 2026 redesign notice. Check which is current before building on the API; the GitHub route works either way.
