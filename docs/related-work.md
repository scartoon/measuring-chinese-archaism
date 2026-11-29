# Related work and bibliography

Compiled from the [scoping report](scoping-report.md) (29 November 2026). Citations give only what was verified; anything missing (pages, venue, year, author) is left out rather than guessed, and unverified items are flagged **[verify]**. "Abstract only" means method details beyond the abstract are not confirmed.

**Novelty verdict (29 Nov 2026): looks open.** Every ingredient exists somewhere, but nobody found in English, Chinese or Japanese estimates a linguistic date for texts across two millennia and reads the gap from the actual date as a measure of archaism, compared across revival movements. Searches covered English web and scholarly search, Baidu Scholar, Google Scholar, CNKI (overseas site) and Wanfang. Forward-citation databases (Semantic Scholar, Crossref) were not reachable, so citation chasing relied on reference lists. One item remains unchecked: Zuoyu Tian's 2025 dissertation.

## Closest work

These are the items a reviewer would compare the project with.

- **Yang Zhihui, Mo Kaijie, Hu Renfen** (Beijing Normal University). 基于预训练语言模型的汉语典雅度研究 [Automatic Measurement of Elegance Based on Generative Pre-trained Language Models]. [PDF](https://ererdewubudesi.github.io/assets/pdf/Automatic_Measurement_of_Elegance_Based_on_Generative_Pre-trained_Language_Models.pdf). **Venue and year [verify]**; copy read may be partial. Elegance index = perplexity under an ancient-Chinese GPT-2 over perplexity under a modern-Chinese GPT-2, tracked over about 1.16 million characters of 《申報》 1872–1949; sharp drop after 1919. *Closest in method:* the same perplexity comparison, but two eras and the classical/vernacular switch rather than archaism within 文言.
- **Storey, Grant, and David Mimno.** 2020. "Like Two Pis in a Pod: Author Similarity Across Time in the Ancient Greek Corpus." *Journal of Cultural Analytics.* DOI [10.22148/001c.13680](https://doi.org/10.22148/001c.13680). [Open copy](https://par.nsf.gov/servlets/purl/10224696). 92 Perseus authors, 250 most frequent word forms, Jensen–Shannon divergence; 23 of the 100 most similar pairs are four or more centuries apart. *Closest in question:* measures author similarity, not a date; no quotation removal mentioned in what was read. First name of Storey from memory **[verify]**.
- **Schalmey, Tilman** (Universität Trier). "Lexeme-based computational dating approaches for Literary Chinese Texts." Conference abstract, [PDF](https://knowl-lingtrans.sciencesconf.org/350368/350368.pdf). **Year and venue [verify].** Dates texts by the temporal profile of their words, using first-attestation quotations in 漢語大詞典; aimed at forgery questions. *Main risk to novelty* if the dissertation extends to measuring archaism: ask him directly.
- **谢序华.** 2011. 《唐宋仿古文言句法》. Beijing: 中华书局 (per catalogue records). And 谢序华. 2013. 〈从唐宋古文与《左传》的比较看唐宋古文主语的发展——唐宋仿古文言与先秦文言句法比较研究〉. 《古汉语研究》. Hand comparison of Tang–Song 古文 syntax with the 左傳; argues imitation 文言 has its own history. *The qualitative hypothesis this project would quantify;* cite as linguistic baseline, mine for features (subject expression, pronouns).
- **Tian, Zuoyu.** 2025. *Language Change in Ancient Chinese: A Computational Approach.* PhD dissertation, Indiana University. ProQuest 32121467. **Not yet read** (abstract not open); preview mentions testing on out-of-domain data. *The one item that could touch the gap measure.* Get through a library or from the author (see [open-items.md](open-items.md)).

## Dating Chinese texts computationally

- **Tian, Zuoyu, and Sandra Kübler.** 2021. "Period Classification in Chinese Historical Texts." In *Proceedings of LaTeCH-CLfL 2021.* [ACL Anthology 2021.latechclfl-1.19](https://aclanthology.org/2021.latechclfl-1.19). 108 biji, four dynasties. Abstract read.
- "A Computational Approach for Dating Chinese Texts: Insights from the Biji Text." [GWU-hosted PDF](https://eall.columbian.gwu.edu/sites/g/files/zaxdzs6041/files/2026-04/19161.pdf). **Authors and venue [verify]** (probably Tian's group). 249 biji, about 17 million characters, Tang to Qing; average F1 62, Ming and Qing hardest to separate (read here as a hint of heavy late-imperial archaizing).
- **Li, Qin, and Huangfu.** 2022. "RoBERTa: An efficient dating method of ancient Chinese texts." Chinese Lexical Semantics workshop, Springer. **First names and pages [verify]**; listing only. Period classifier, no archaism angle.
- **Wei, Yuting, et al.** 2025. DPLM (diachronic pretrained language model). *Information Processing & Management* 62(1). DOI [10.1016/j.ipm.2024.103925](https://doi.org/10.1016/j.ipm.2024.103925). [Code](https://github.com/yuting-wei/DPLM) (no licence). Time-aware BERT-style model, pre-Qin to Qing; evaluated on word-sense disambiguation, not dating.
- **魏钰婷.** 2025. PhD dissertation on time-aware representations of 古诗文, 北京邮电大学. **Title [verify].** Diachronic word meaning, not text dating. (Possibly the same author as DPLM [verify].)
- **Liu, Alex.** 2026. Lüshi-1840. arXiv [2610.16201](https://arxiv.org/abs/2610.16201). 983M-parameter model on 12,262 pre-1840 books (1.28 billion characters); reports that open collections carry unreliable dynasty labels. Promised re-dated book list would be a free second opinion on dates. Abstract only.
- Period-aware infrastructure (not overlap): TFPLM (2026); a CCL 2025 word-segmentation paper with period embeddings. **Full citations [verify].**

## Diachronic and register studies

- **Wong, Tak-sum, and John S. Y. Lee.** 2019. "Vernacularization in Medieval Chinese: A Quantitative Study on Classifiers." *Digital Scholarship in the Humanities* 34(1). DOI [10.1093/llc/fqy012](https://doi.org/10.1093/llc/fqy012) (advance access 2018). Classifiers, demonstratives and copulae in 40 million characters of the Buddhist canon; vernacular style spreads from about 150 CE and recedes in the Northern Song. Abstract only; **author first names and exact title [verify]**.
- **Song and Lei.** 2025. "Lexical bloom, syntactic retreat." *Corpus Linguistics and Linguistic Theory.* DOI [10.1515/cllt-2024-0125](https://doi.org/10.1515/cllt-2024-0125). Lexical and syntactic entropy over 11 periods, about 25 million tokens. **Full title, authors' names [verify];** journal inferred from DOI.
- **李斌, 刘雪扬.** 2018. 〈基于《汉语大词典》的汉语词汇历时演变计量研究〉. 《南京师大学报(社会科学版)》. Over 800,000 era-tagged citations under 300,000+ entries; survival curve for vocabulary. *Resource:* the dated-citation table a Schalmey-style lexical cross-check would need.
- **冯胜利.** Register papers on formal and 莊典 written style: 《中国语文》 2010; 《世界汉语教学》 2006. **Titles [verify].** Theory of what "classical register" means.
- **赵鑫.** 2016. MA thesis on object fronting across ten official histories, 上海外国语大学. **Title [verify].** Nearest corpus count of one archaic feature over two millennia of 文言.

## Tang–Song 古文 and imitation 文言

- **Van Hoey, Thomas.** 2014. "De guwen yundong 古文运动 tijdens de Tang en Song: Ideologische én stilistische vernieuwing?" MA thesis, KU Leuven (in Dutch). [PDF](https://thomasvanhoey.netlify.app/files/MA_sinology.pdf). MFW n-gram stylometry over five groups; concludes 韓愈, 柳宗元 and 梁肅 are the main innovators. Chapters 6–8 unreadable in the served copy.
- **東英寿** (PI). 2004–07. 唐宋古文の實用面に関する文体論的研究. KAKEN project [16520213](https://kaken.nii.ac.jp/ja/grant/KAKENHI-PROJECT-16520213), Kyushu University. Outputs include 東英寿, 「虚詞の使用から見た歐陽脩『五代史記』の文体の特色」, 『中国文学論集』 36 (2007), and a 2007 talk 「唐宋古文における計量言語学的考察」. Read for 虛詞 as a style marker.
- **柳士镇.** 2026. 〈从选择问句式看韩愈的仿古行文〉. 《长江学术》 2026(1). 韓愈 uses only 为 among post-Han disjunctive connectives. *External check for the pilot.*
- **张钊.** 2026. 〈论唐代复古文士革新文风文体的早期探索〉. 《北京师范大学学报(社会科学版)》. Hand-counted 隔句對 rates for nine early Tang 復古 writers. *External check for the pilot.*
- 谢序华, 张振羽. 2008. On idioms in 《韩昌黎全集》. 《怀化学院学报》. **Title [verify].**
- 谢序华. 2012. On why a post-Wei-Jin 文言史 is needed. 《怀化学院学报》. **Title [verify].**
- 张文锦. 2015. On first-person pronouns in 唐宋仿古文言. 《科教导刊》. **Title [verify].**
- **刁晏斌.** 2017. 〈关于文言史的几个问题〉. 《陕西师范大学学报》.
- 刁晏斌, 刘兴忠. 2019. On 林纾's translations. 《北京师范大学学报(社会科学版)》. **Title [verify].** Notes features absent from both 唐宋仿古文言 and 桐城派 古文.
- **王涵.** 2024. 論明清科舉後場的「擬古」文. 《中南大学学报》. [Link](https://zndxsk.csu.edu.cn/info/1181/4012.htm). Qualitative.

## Text reuse (for quotation masking)

- **Sturgeon, Donald.** 2018. "Unsupervised identification of text reuse in early Chinese literature." *Digital Scholarship in the Humanities* 33(3). [Repository record](https://durham-repository.worktribe.com/output/1327041/unsupervised-identification-of-text-reuse-in-early-chinese-literature).
- **Sturgeon, Donald.** 2018. "Digital approaches to text reuse in the early Chinese corpus." *Journal of Chinese Literature and Culture* 5(2). [Repository record](https://durham-repository.worktribe.com/output/1292467/digital-approaches-to-text-reuse-in-the-early-chinese-corpus).

## Dating philology and the validation texts

- **黄甜甜.** 2024. 〈论古书年代学中“同时资料”断代法的重要性〉. 《中国文献学研究》. The philological principle the era models put into numbers.
- **罗军凤.** 2017. 〈现代语言学方法与中国古籍的辨伪与断代〉. 《西安交通大学学报(社会科学版)》 2017(3). Review of function-word dating from Karlgren through Dobson and Pines.
- **郭爱涛.** 2013. PhD dissertation on function words in 《尚书孔传》, 扬州大学. **Title [verify].** Possible features for the 尚書 validation.
- 閻若璩. 《尚書古文疏證》. The case against the Old Text chapters.
- 楊伯峻. Linguistic argument for a late date of 《列子》. **Exact work [verify].**
- 刘禾. 1980. On 《列子》. 《东北师大学报》. 权光镐. 2002. Disputing 楊伯峻's linguistic dating of 《列子》. 《山西大学学报》. 郑杰文. 2006. On 《墨子》's 《尚書》 quotations. **Titles [verify].** All philological; no statistical dating of either text turned up.

## Greek precedent

- "Measuring Greekness: A novel computational methodology to analyze syntactical constructions and quantify the stylistic phenomenon of Attic oratory." Dissertation, Universität Leipzig, 2017. [Catalogue record](https://www.katalog.fh-zwickau.de/Record/22-15-qucosa2-319358). **Author very probably Eleni Bozia [verify].** Treebank syntax rather than vocabulary.

## Data and tools

- **Young.** 2026. OpenQTS. In *Proceedings of AACL 2026* (long papers). [PDF](https://aclanthology.org/2026.aacl-long.64.pdf). Linked Tang poems to CBDB; period assigned to 72%: a realistic coverage benchmark.
- Universal Dependencies Kanbun tools (Classical Chinese POS tagging). **Stated from memory [verify].**
- KenLM (n-gram language model toolkit). Corpora are listed in [data-sources.md](data-sources.md).
