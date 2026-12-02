# Blind pairs test: reader picks (Claude as reader)

Made 2026-12-02 from `passages.txt` only. I did not open the pair list, the
answer key, `docs/pilot-results.md`, any scoring output, or their history.
Each line names the passage I judge to be by the archaizer (韓愈 or 柳宗元).

**Caveat for scoring.** Most of these are famous pieces I recognise, so most
picks are recognition, not a reading of style. That makes this a weak "human
reader" baseline and a strong memorisation case. Each pick is tagged:
`recognised` (I know the piece), `style` (judged from the language), or
`guess` (random, seed 0). No pair needed a random guess.

| Pair | Genre | Pick | Basis | Reason |
|---|---|---|---|---|
| 1 | 書 | A | recognised | 韓愈 上宰相書 ("有人生二十八年矣"); B reads as 白居易's letter to 楊虞卿. |
| 2 | 序 | A | recognised | 韓愈 張中丞傳後敘; B is ornate parallel send-off prose. |
| 3 | 記 | B | recognised | 柳宗元 嶺南節度饗軍堂記; A's balanced 以…故 clauses read as 白居易. |
| 4 | 碑誌 | B | recognised | 韓愈 南海神廟碑 (乾端坤倪軒豁呈露); A is a plain career-list epitaph. |
| 5 | 書 | B | recognised | 柳宗元 答韋中立論師道書 (孫昌胤 capping anecdote); A is an imperial edict to 尚結贊. |
| 6 | 序 | A | recognised | 柳宗元 柳宗直西漢文類序; B is court-style parallel prose. |
| 7 | 記 | B | recognised | 柳宗元 監祭使壁記 (opens with 檀弓, terse institutional history); A is 白居易 廬山草堂記. |
| 8 | 碑誌 | A | recognised | 韓愈 曹成王碑 (clipped, odd verbs like 捁, 咋); B is parallel encomium. |
| 9 | 序 | B | recognised | 韓愈 送鄭尚書序 (嶺之南其州七十); A is a 權德輿-style 送序. |
| 10 | 記 | B | recognised | 柳宗元 興州江運記 (焚以炎火沃以食醯); A is 白居易 (楊漢公 pavilions, 西方幀記). |
| 11 | 碑誌 | A | recognised | 韓愈 處州孔子廟碑; B is a Buddhist master's stele. |
| 12 | 書 | A | recognised | 柳宗元 exile letter (僕之罪在年少好事); B is a court letter to the Uighur khagan. |
| 13 | 序 | B | recognised | 韓愈 送湖南李正字序 (self-named 愈); A ends in a Buddhist 幢記. |
| 14 | 記 | B | recognised | 柳宗元 盩厔縣新食堂記; A is 白居易 冷泉亭記. |
| 15 | 碑誌 | B | style | Short 韓氏 epitaph with terse 友而愛而忠孝宜之 inscription; A is heavy parallel encomium of a great minister. |
| 16 | 表狀 | A | style | Both are court prose. A reads like 柳宗元's 為耆老等請復尊號表; B is 陸贄-style argued memorial. Lower confidence. |
| 17 | 書 | B | recognised | 韓愈 答侯繼書 (裴子自城來); A is an edict to 昭義 troops. |
| 18 | 序 | B | recognised | 柳宗元 送序 (自吾竄永州三年); A is parallel-prose biography. |
| 19 | 記 | A | recognised | 柳宗元 館驛使壁記 (its 其驛…其蔽曰…其關曰 survey); B is ornate Buddhist 記. |
| 20 | 碑誌 | B | recognised | 柳宗元 終南山祠堂碑; A reads as 元稹 (予在中書時, 御史理東臺). |
| 21 | 表狀 | B | style | Weakest pick. Both are congratulatory court prose; B's 啟 to a minister fits 柳宗元's 賀 pieces, A is dated 長慶元年 翰林-style. Low confidence. |
| 22 | 書 | A | recognised | 韓愈 上張僕射第二書 (polo, self-named 愈); B is a 陸贄-style memorial. |
| 23 | 序 | A | style | Loose, plain-syntax send-off with a fishing simile; B is dense parallel prose (文集序 for 李栖筠). |
| 24 | 記 | B | recognised | 柳宗元 永州鐵爐步志; A is 白居易 沃洲山禪院記. |
| 25 | 碑誌 | B | recognised | 韓愈 孔戣墓誌 (淡菜蛤蚶 tribute, 蕃舶 tax); A is parallel epitaph for 賈耽. |
| 26 | 表狀 | A | recognised | 柳宗元 陳京行狀 (京議得矣); B is 白居易's memorial on 閿鄉 prisoners. |

Summary: 22 recognised, 4 style (pairs 15, 16, 21, 23), 0 random guesses.
