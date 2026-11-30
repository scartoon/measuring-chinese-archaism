"""Genre tags from piece titles (counting rule 6 in docs/data-sources.md).

A title is first stripped of trailing counters and riders (一首, 二首, 并序,
代某人作 ...); then the longest matching suffix wins. When the title gives no
answer, the collection's own section heading (書, 表狀, 碑誌 ...) is tried.
Unresolved pieces get "" and are listed for hand tagging.

Groups used by the pilot (pilot-plan.md step 3): 書, 序, 記, 碑誌, 表狀.
"""
from __future__ import annotations

import re

# suffix -> (fine genre, pilot group). Longest suffix is tried first.
SUFFIXES: dict[str, tuple[str, str]] = {
    "墓誌銘": ("墓誌銘", "碑誌"), "墓誌": ("墓誌銘", "碑誌"), "墓銘": ("墓誌銘", "碑誌"),
    "誌銘": ("墓誌銘", "碑誌"), "墓表": ("墓表", "碑誌"), "神道碑銘": ("神道碑", "碑誌"),
    "神道碑": ("神道碑", "碑誌"), "碑銘": ("碑", "碑誌"), "碣銘": ("碑", "碑誌"), "墓碣銘": ("碑", "碑誌"), "墓碣": ("碑", "碑誌"),
    "塔銘": ("碑", "碑誌"), "壙銘": ("墓誌銘", "碑誌"), "墓版": ("墓誌銘", "碑誌"), "碑文": ("碑", "碑誌"),
    "碑": ("碑", "碑誌"), "碣": ("碑", "碑誌"), "誌": ("墓誌銘", "碑誌"),
    "行狀": ("行狀", "碑誌"),
    "表": ("表", "表狀"), "狀": ("狀", "表狀"), "奏": ("奏", "表狀"), "疏": ("疏", "表狀"),
    "劄子": ("劄子", "表狀"), "牒": ("牒", "表狀"), "牋": ("牋", "表狀"), "箋": ("牋", "表狀"),
    "書": ("書", "書"), "啓": ("啟", "書"), "啟": ("啟", "書"), "簡": ("書", "書"),
    "序": ("序", "序"), "敘": ("序", "序"), "引": ("序", "序"), "後序": ("序", "序"),
    "記": ("記", "記"),
    "說": ("說", "論說"), "論": ("論", "論說"), "解": ("解", "論說"), "辯": ("辯", "論說"),
    "辨": ("辯", "論說"), "原": ("原", "論說"), "議": ("議", "論說"), "對": ("對", "論說"),
    "傳": ("傳", "傳"),
    "祭文": ("祭文", "哀祭"), "弔文": ("弔文", "哀祭"), "哀辭": ("哀辭", "哀祭"), "誄": ("誄", "哀祭"),
    "制": ("制", "詔令"), "詔": ("詔", "詔令"), "敕": ("敕", "詔令"), "勅": ("敕", "詔令"),
    "誥": ("誥", "詔令"), "冊文": ("冊文", "詔令"), "策問": ("策問", "詔令"),
    "賦": ("賦", "賦"), "銘": ("銘", "銘贊"), "贊": ("贊", "銘贊"), "讚": ("贊", "銘贊"),
    "頌": ("頌", "銘贊"), "箴": ("箴", "銘贊"),
    "詩": ("詩", "詩"), "歌": ("詩", "詩"), "行": ("詩", "詩"), "吟": ("詩", "詩"),
    "曲": ("詩", "詩"), "詞": ("詩", "詩"), "謠": ("詩", "詩"), "絕句": ("詩", "詩"),
}
SECTION_GROUPS: dict[str, str] = {
    "書": "書", "書啟": "書", "書啓": "書", "啟": "書", "啓": "書",
    "序": "序", "記": "記", "碑誌": "碑誌", "碑": "碑誌", "墓誌": "碑誌", "碑銘": "碑誌",
    "表": "表狀", "狀": "表狀", "表狀": "表狀", "奏議": "表狀", "奏草": "表狀", "中書奏議": "表狀",
    "制誥": "詔令", "制": "詔令", "詔": "詔令", "賦": "賦", "雜著": "", "古詩": "詩",
    "律詩": "詩", "雜文": "", "祭文": "哀祭", "論": "論說", "說": "論說", "傳": "傳",
}

RIDER_RE = re.compile(
    r"(并序|並序|并引|并銘|并詩|并贊|有序|代[^\s]{1,8}作|[一二三四五六七八九十百]+首|[一二三四五六七八九十]+章|上|下)$")
_ORDERED = sorted(SUFFIXES, key=len, reverse=True)


def strip_riders(title: str) -> str:
    prev = None
    t = title
    while prev != t:
        prev = t
        t = RIDER_RE.sub("", t)
    return t or title


def tag(title: str, section: str = "") -> tuple[str, str, str]:
    """Return (fine_genre, pilot_group, source) where source is title/section/""."""
    t = strip_riders(title)
    if re.match(r"^祭.*文$", t) or re.match(r"^弔.*文$", t):
        return "祭文", "哀祭", "title"
    if len(t) <= 3 and t.startswith("原"):          # 原道, 原性, 原毀 ...
        return "原", "論說", "title"
    for suf in _ORDERED:
        if t.endswith(suf):
            fine, group = SUFFIXES[suf]
            return fine, group, "title"
    if section in SECTION_GROUPS and SECTION_GROUPS[section]:
        return section, SECTION_GROUPS[section], "section"
    return "", "", ""
