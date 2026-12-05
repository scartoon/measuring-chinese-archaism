"""Unit tests on small synthetic inputs (no network, no corpus needed)."""
import sqlite3
import textwrap
from pathlib import Path

import numpy as np
import pytest

from archaism import genre
from archaism.catalog import parse_catalog_file, parse_dates, parse_resp, role_class
from archaism.cbdb import CBDB, link_person
from archaism.dating import TextDate, date_text, dynasty_span, in_era, load_dynasties
from archaism.mandoku import split_pieces
from archaism.ngram import KgramIndex, kgram_hashes
from archaism.normalize import Normalizer
from archaism.pilot import chunk_spans, subsample, PoolPiece
from archaism.quotes import mask_formulas, mask_text, to_spans, unmasked_segments

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"


# -- catalog -----------------------------------------------------------------

CATALOG = textwrap.dedent("""\
    #-*- mode: org; -*-
    ** KR4c ZB4c 別集類-唐
    *** KR4c0048 柳河東集-唐-柳宗元
    :PROPERTIES:
    :KR_ID: KR4c0048
    :SOURCE:   四庫全書 文淵閣版, V1076.1, p1
    :EXTENT: 45 卷
    :_RESP:    （唐）柳宗元,（宋）韓醇
    :END:
    **** 人物
    ***** 柳宗元
          :PROPERTIES:
          :DYNASTY:  唐
          :FUNCTION: 撰
          :DATES:    733 - 819
          :END:

    ***** 韓醇
          :PROPERTIES:
          :DYNASTY:  宋
          :FUNCTION: 詁訓
          :END:

    **** 版本
    ***** WYG
    **** 外集
          :PROPERTIES:
          :TYPE:   appendix
          :END:
    """)


def test_catalog_parse(tmp_path):
    f = tmp_path / "KR4c.txt"
    f.write_text(CATALOG, encoding="utf-8")
    [e] = parse_catalog_file(f)
    assert e.kr_id == "KR4c0048" and e.title == "柳河東集"
    assert e.dynasty == "唐" and e.editions == ["WYG"] and e.appendices == ["外集"]
    assert [p.name for p in e.primary_authors] == ["柳宗元"]
    assert e.persons[0].birth == 733  # the catalog's error, kept as stated


def test_parse_dates_and_resp():
    assert parse_dates("1130 - 1200") == (1130, 1200, None)
    assert parse_dates("ca. -145 - ca. -86") == (-145, -86, None)
    assert parse_dates("d. 644") == (None, 644, None)
    assert parse_dates("fl. 806 - 820") == (None, None, 806)
    assert parse_dates("12th cent") == (None, None, None)
    assert parse_resp("（唐）柳宗元,（宋）韓醇") == [("唐", "柳宗元"), ("宋", "韓醇")]
    assert role_class("奉敕撰") == "author" and role_class("注") == "commentator"


# -- dating ------------------------------------------------------------------

def test_dynasty_span():
    dyn = load_dynasties(CONFIG / "dynasties.tsv")
    assert dynasty_span("唐", dyn) == ((618, 907), False)
    span, unc = dynasty_span("唐後期?", dyn)
    assert unc and span[0] > 800 and span[1] == 907
    assert dynasty_span("後漢", dyn)[0] == (25, 220)


def test_date_text_flags_catalog_cbdb_mismatch(tmp_path):
    f = tmp_path / "KR4c.txt"
    f.write_text(CATALOG, encoding="utf-8")
    [e] = parse_catalog_file(f)
    dyn = load_dynasties(CONFIG / "dynasties.tsv")
    links = {("柳宗元", "唐"): {"status": "matched", "personid": 3874, "birth": 773, "death": 819}}
    td = date_text(e, links, dyn, {}, (set(), set()))
    assert (td.date_lo, td.date_hi, td.rule, td.tier) == (793, 819, "life_dates", "A")
    assert "catalog_cbdb_mismatch" in td.flags
    td2 = date_text(e, {}, dyn, {}, (set(), set()))
    assert td2.tier == "B" and "no_cbdb_match" in td2.flags   # catalog dates only
    td3 = date_text(e, links, dyn, {}, (set(), {"柳河東集"}))
    assert td3.tier == "C" and "disputed" in td3.flags


def test_in_era():
    td = TextDate("x", "t", "KR3a", 47, 97, "life_dates", "A")
    assert in_era(td, 25, 420) and not in_era(td, 50, 420)


# -- CBDB linking on a tiny fixture database ----------------------------------

@pytest.fixture
def cbdb(tmp_path):
    db = tmp_path / "cbdb.sqlite3"
    con = sqlite3.connect(db)
    con.executescript("""
        CREATE TABLE BIOG_MAIN (c_personid INTEGER, c_name_chn TEXT, c_birthyear INTEGER,
            c_deathyear INTEGER, c_index_year INTEGER, c_dy INTEGER,
            c_fl_earliest_year INTEGER, c_fl_latest_year INTEGER);
        CREATE TABLE DYNASTIES (c_dy INTEGER, c_dynasty_chn TEXT, c_start INTEGER, c_end INTEGER);
        CREATE TABLE ALTNAME_DATA (c_personid INTEGER, c_alt_name_chn TEXT);
        CREATE TABLE BIOG_TEXT_DATA (c_textid INTEGER, c_personid INTEGER);
        CREATE TABLE TEXT_CODES (c_textid INTEGER, c_title_chn TEXT);
        INSERT INTO DYNASTIES VALUES (0, '未詳', 0, 0), (6, '唐', 618, 907), (15, '宋', 960, 1279);
        INSERT INTO BIOG_MAIN VALUES (3874, '柳宗元', 773, 819, 812, 6, 0, 0);
        INSERT INTO BIOG_MAIN VALUES (9001, '王某', 0, 0, 800, 6, 0, 0);
        INSERT INTO BIOG_MAIN VALUES (9002, '王某', 0, 0, 820, 6, 0, 0);
        INSERT INTO BIOG_MAIN VALUES (9003, '王某', 1100, 1160, 1140, 15, 0, 0);
        INSERT INTO BIOG_MAIN VALUES (9101, '陳某', 0, 0, 0, 0, 0, 0);
        INSERT INTO BIOG_MAIN VALUES (9201, '李某', 805, 831, 805, 6, 0, 0);
        INSERT INTO ALTNAME_DATA VALUES (3874, '柳子厚');
        INSERT INTO TEXT_CODES VALUES (1, '王某文集');
        INSERT INTO BIOG_TEXT_DATA VALUES (1, 9002);
    """)
    con.commit()
    con.close()
    return CBDB(db)


def test_link_unique_and_altname(cbdb):
    l = link_person(cbdb, "柳宗元", (618, 907), "唐")
    assert l.status == "matched" and l.birth == 773
    assert link_person(cbdb, "柳子厚", (618, 907), "唐").personid == 3874


def test_link_disambiguates_by_text_and_dynasty(cbdb):
    # the Song namesake is ruled out by dynasty; the text link picks 9002
    l = link_person(cbdb, "王某", (618, 907), "唐", title="王某集")
    assert l.status == "matched" and l.personid == 9002
    l2 = link_person(cbdb, "王某", (618, 907), "唐", title="別的書")
    assert l2.status == "ambiguous" and len(l2.candidates) == 2


def test_link_guards_against_wrong_person(cbdb):
    # undated person of unknown dynasty: no basis for a match
    assert link_person(cbdb, "陳某", (265, 420), "晉").status == "none"
    # sole candidate, but 15 years off the catalog dates and no text link
    l = link_person(cbdb, "李某", (618, 907), "唐", cat_birth=790, cat_death=816)
    assert l.status == "ambiguous" and l.personid is None and "15 years" in l.note
    # a 40-year gap with no text link also needs a person, even when (as for
    # 柳宗元, whose catalog birth year 733 is a typo) CBDB is in fact right;
    # in the real CBDB a text link to his collection settles it
    assert link_person(cbdb, "柳宗元", (618, 907), "唐", cat_birth=733,
                       cat_death=819).status == "ambiguous"


# -- cleaning ----------------------------------------------------------------

def norm():
    return Normalizer(CONFIG, None)


def test_normalizer():
    n = norm()
    assert n("旣爲之，敎也。") == "既為之教也"
    assert n("于") == "于"                      # 于/於 deliberately not merged
    assert n("玄元") == "元元"                   # Qing taboo class
    assert n("&KR0058;") == chr(0xF0000 + 58)   # unknown gaiji -> stable placeholder


SBCK = textwrap.dedent("""\
    # -*- mode: mandoku-view; -*-
    #+PROPERTY: JUAN 16
    #+PROPERTY: FILE SB04n0294-016某集-卷第十六.
    <pb:KR9x0001_SBCK_016-1a>¶
    某集卷之十六(考異音/釋附)¶
    　　書¶
    　　　上宰相書¶
    正月二十七日前郷貢進士某謹伏光範門下再拜獻書相¶
    公閤下(書下或有于/字方云)詩之序曰菁菁者莪樂育材也¶
    　　　答李生書¶
    愈白李生足下生之書辭甚高而其問何下而恭也能如是¶
    #+PROPERTY: FILE SB04n0295-016某集附錄-一卷.
    　　　某君行狀¶
    君諱某字某此為他人所作不應計入作者之文字數十字¶
    """)


def test_split_pieces(tmp_path):
    d = tmp_path / "KR9x0001"
    d.mkdir()
    (d / "KR9x0001_016.txt").write_text(SBCK, encoding="utf-8")
    ps = split_pieces("KR9x0001", d, norm())
    assert [p.title for p in ps] == ["上宰相書", "答李生書"]   # 附錄 part skipped
    assert ps[0].section == "書"
    assert "或有" not in ps[0].text and ps[0].text.startswith("正月二十七日")
    assert ps[0].text.endswith("詩之序曰菁菁者莪樂育材也")


def test_indented_commentary_is_body(tmp_path):
    """水經注-style: 注 indented one cell, filling the line, is not a title."""
    d = tmp_path / "KR9x0002"
    d.mkdir()
    lines = ["#+PROPERTY: JUAN 1", "水經注卷一¶", "　　河水¶", "崑崙墟在西北¶"]
    lines += ["　" + "三成爲崑崙丘崑崙說曰崑崙之山三級下曰樊桐"[:19] + "¶"] * 6
    lines += ["　去嵩高五萬里¶", "去嵩高五萬里地之中也¶"]
    (d / "KR9x0002_001.txt").write_text("\n".join(lines), encoding="utf-8")
    ps = split_pieces("KR9x0002", d, norm())
    assert len(ps) == 1 and ps[0].title == "河水"
    assert ps[0].text.count("三成") == 6 and "去嵩高五萬里去嵩高" in ps[0].text


def test_front_matter_in_single_juan_file(tmp_path):
    d = tmp_path / "KR9x0003"
    d.mkdir()
    txt = "\n".join(["#+PROPERTY: JUAN 提要", "　　提要¶", "　　　　(臣/)等謹案此書一卷¶",
                     "#+PROPERTY: JUAN 某書", "　某書¶", "開元中有某人好讀書¶"])
    (d / "KR9x0003_000.txt").write_text(txt, encoding="utf-8")
    ps = split_pieces("KR9x0003", d, norm())
    assert [p.text for p in ps] == ["開元中有某人好讀書"]


def test_genre_tags():
    assert genre.tag("上宰相書")[1] == "書"
    assert genre.tag("送孟東野序")[1] == "序"
    assert genre.tag("柳子厚墓誌銘")[1] == "碑誌"
    assert genre.tag("唐河中府法曹張君墓碣銘")[1] == "碑誌"
    assert genre.tag("獻平淮夷雅表一首")[1] == "表狀"
    assert genre.tag("祭十二郎文")[1] == "哀祭"
    assert genre.tag("原道")[1] == "論說"
    assert genre.tag("無題", "表狀")[1:] == ("表狀", "section")


# -- n-grams, masking, chunks -------------------------------------------------

def test_kgram_hashes_match_substrings():
    h = kgram_hashes("甲乙丙丁甲乙丙", 3)
    assert len(h) == 5 and h[0] == h[4] and h[0] != h[1]


def test_mask_reuse_and_formula():
    idx = KgramIndex(4)
    idx.add("學而時習之不亦說乎")
    idx.finalize()
    text = "吾嘗聞學而時習之此言是也"
    m = mask_text(text, idx, 4, formulas=False)
    assert "".join(c for c, x in zip(text, m) if x) == "學而時習之"
    assert to_spans(m) == [[3, 8]]
    assert unmasked_segments(text, m) == ["吾嘗聞", "此言是也"]
    f = mask_formulas("故詩曰樂只君子邦家之基也", 4)
    assert "".join(c for c, x in zip("故詩曰樂只君子邦家之基也", f) if x) == "詩曰樂只君"
    assert not mask_formulas("子曰學而時習之", 4).any()   # reported speech is not a book


def test_chunk_spans():
    mask = np.zeros(700, dtype=bool)
    assert chunk_spans(mask, 300, 150) == [(0, 300), (300, 700)]   # last 100 merged
    mask2 = np.zeros(800, dtype=bool)
    assert chunk_spans(mask2, 300, 150) == [(0, 300), (300, 600), (600, 800)]
    mask3 = np.zeros(400, dtype=bool)
    mask3[0:100] = True                                             # masked chars do not count
    assert chunk_spans(mask3, 300, 150) == [(0, 400)]


def test_subsample_budget_and_cap():
    pool = [PoolPiece(f"a{i}", "KR6x", "KR6", ["甲" * 100], 100) for i in range(20)]
    pool += [PoolPiece(f"b{i}", "KR3x", "KR3", ["乙" * 100], 100) for i in range(20)]
    chosen = subsample(pool, 1000, 0.6, seed=1)
    by_div = {}
    for pp, n in chosen:
        by_div[pp.division] = by_div.get(pp.division, 0) + sum(len(s) for s in pp.segments[:n])
    assert sum(by_div.values()) == 1000 and max(by_div.values()) <= 600
    assert subsample(pool, 1000, 0.6, seed=1) == chosen                # reproducible


# --- scoring (added 2 December 2026) ---------------------------------------

def test_achievable_budget_respects_division_cap():
    from archaism.pilot import achievable
    # one division of 842 and others totalling 484: with a 50% cap the era can
    # supply at most 2 * 484 = 968
    assert achievable({"KR2": 842, "KR1": 5, "KR3": 69, "KR4": 410}, 0.5) == 968
    assert achievable({"KR2": 100, "KR3": 100}, 0.5) == 200
    assert achievable({"KR2": 100}, 1.0) == 100


def test_channels_and_weights():
    import numpy as np
    from archaism.score import era_weights, transform, unmasked_spans
    fw = {"之", "也"}
    assert transform("學之道也", "function", fw) == ["X", "之", "X", "也"]
    assert transform("學之道也", "content", fw) == ["學", "F", "道", "F"]
    assert unmasked_spans(10, [[2, 4], [7, 8]]) == [(0, 2), (4, 7), (8, 10)]
    w = era_weights(np.array([[10.0, 11.0]]))      # one bit apart: 2/3 vs 1/3
    assert abs(w[0, 0] - 2 / 3) < 1e-9


def test_spearman_and_binomial():
    from archaism.results import binom_tail, spearman
    assert abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-12
    assert abs(binom_tail(18, 26) - 0.0378) < 0.0005


# -- archaism index (docs/archaism-index.md) ----------------------------------

def _chunk(kr, role, author, genre, mt, cl, n=300, pid=None):
    return {"piece_id": pid or f"{kr}:{author}:{genre}", "kr_id": kr, "role": role, "author": author,
            "title": "t", "genre_group": genre, "shared_genre": "True", "n_unmasked": str(n),
            "bits_mid_tang": str(mt), "bits_classical": str(cl)}


def test_archaism_index_ruler_and_gap():
    from archaism.index import gaps, piece_ai, ruler, ruler_check
    cfg = {"era": [{"heldout": ["C1", "C2"]}, {"heldout": "M"}, {"heldout": "T1"}]}
    chunks = [_chunk("C1", "sanity", "", "", 10.0, 8.0),          # lean 2
              _chunk("C2", "sanity", "", "", 9.0, 8.0, n=100),    # lean 1
              _chunk("C2", "sanity", "", "", 11.0, 8.0, n=100),   # lean 3 -> text lean 2
              _chunk("M", "sanity", "", "", 8.5, 8.0),            # lean 0.5
              _chunk("T1", "sanity", "", "", 8.0, 9.0)]           # lean -1
    r = ruler(chunks, cfg)
    assert r["C"] == 2.0 and r["T"] == -1.0 and r["D"] == 3.0
    rc = ruler_check(r, {"C1": -300, "C2": -80, "M": 200, "T1": 800})
    assert rc["passed"]
    for i, (a, lean) in enumerate([("陸贄", -1.0), ("權德輿", -1.0), ("韓愈", 0.5), ("柳宗元", 0.2)]):
        chunks.append(_chunk("X", "target", a, "書", 9.0 + lean, 9.0, pid=f"p{i}"))
    ps = piece_ai(chunks, r)
    assert {p["author"]: round(p["ai"], 3) for p in ps} == {"陸贄": 0.0, "權德輿": 0.0, "韓愈": 0.5, "柳宗元": 0.4}
    g = {x["author"]: x["gap"] for x in gaps(ps, n_boot=10)["rows"]}
    assert round(g["韓愈"], 3) == 0.5 and round(g["韓愈+柳宗元"], 3) == 0.45


def test_variant_table_v1():
    n = Normalizer(CONFIG)
    assert n("䇿扵爲翺") == "策於為翱"          # edition glyphs merged
    assert n("于於余餘云雲后後号號") == "于於余餘云雲后後号號"   # never merged (Simon, 2 Dec)
    targets = set(n.variants.values())
    assert not targets & set(n.variants)        # no chains: one lookup is enough
