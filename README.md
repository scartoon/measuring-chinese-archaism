# Measuring Chinese Archaism

How deliberately, and how successfully, did Chinese writers imitate older language across two thousand years of Classical Chinese? This project tries to put a number on it.

> **Status: early scoping.** There is no code or data here yet. The method, the corpora and the prior literature are still being assessed, and everything below is a plan, not a result.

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

## Candidate data

| Source | Notes |
| --- | --- |
| [Kanseki Repository](https://www.kanripo.org/) (Kanripo) | Large open collection of premodern Chinese texts |
| [Chinese Text Project](https://ctext.org/) (ctext.org) | Large curated collection; terms restrict redistribution |
| 殆知閣 corpus | Large open-access dump of classical texts |
| [China Biographical Database](https://projects.iq.harvard.edu/cbdb) (CBDB) | Author life dates, for dating texts by author |

Size, licence and metadata quality for each source are still being assessed. Dating metadata in open collections is known to be patchy, so each text's date and its basis will be recorded explicitly.

## Known methodological risks

- **Unreliable dating metadata.** Open corpora often carry missing or wrong dynasty labels, so the dated corpus has to be built and checked deliberately.
- **Quotation.** Archaizing writers quote old texts directly. Unless quotations are detected and removed, the method would just measure how much a writer quotes.
- **Genre.** Genre confounds era, so comparisons should be made within a genre.
- **Circularity.** Era models trained on the very archaizing texts under study would be circular. Vernacular-leaning genres (筆記, Buddhist texts, legal and administrative documents) may help anchor what each era's language actually was.
- **Vocabulary vs. grammar.** Models track vocabulary more than grammar, and vocabulary is easier to imitate. Grammatical and function-word (虛詞) features should be measured separately.

## Related work

This project builds on existing work in computational stylometry and diachronic Chinese linguistics, including quantitative studies of Tang–Song 古文, research on vernacularization and on dating Literary Chinese texts, and a close Greek precedent measuring imitation of earlier Greek (Atticism) computationally. A proper literature review, covering Chinese-language scholarship as well as English, is in progress, and no claim of novelty is made until it is done.

## Reproducibility and data policy

- **Corpus texts are never committed to this repository.** Source licences vary, and some (notably ctext.org) restrict redistribution. Instead the repository will hold download scripts and a manifest recording each source, edition and retrieval date. Downloaded texts live under `data/`, which is git-ignored.
- Counting rules, normalization choices and dating evidence will be recorded alongside the code.
- Derived data (tables, scores, results) may later be released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) so that it can be cited.

## Licence

Code is released under the [MIT License](LICENSE). Third-party texts remain under their own licences and are not distributed here.
