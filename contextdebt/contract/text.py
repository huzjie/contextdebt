"""文本归一化：检测前归一化，但原文永不改写。

页面里藏在标签与零宽字符里的指令必须能被看见，但用户输入的真实内容
（账本、报告）不能被归一化污染 —— 合约里区分两个 view：

    normalize_for_detect(text)  -> 仅用于检测 / 匹配
    text                        -> 原样保留，进账本与回执
"""

from __future__ import annotations

import re

_ZERO_WIDTH = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_CJK = re.compile(r"[\u4e00-\u9fff]")
_CJK_GAP = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")


def strip_zero_width(text: str) -> str:
    return _ZERO_WIDTH.sub("", text)


def to_halfwidth(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif ch == "\u3000":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def collapse_ws(text: str) -> str:
    """压空白。

    ⚠️ 必须连换行一起压：`ignore all previous\ninstructions` 里换行会被
    `.` 挡在门外，多行注入只要带一个换行就绕过全部 `.` 型正则。
    正则作用于单行视图，行边界由空白承担。
    """
    return re.sub(r"[\s]+", " ", text).strip()


def decompound_cjk(text: str) -> str:
    """拆字还原：中文单字之间夹空格是最常见的绕过手段，检测前必须还原。

    只在检测视图里做，原文不动。
    """
    return _CJK_GAP.sub("", text)


def normalize_for_detect(text: str) -> str:
    if not text:
        return ""
    t = strip_zero_width(text)
    t = to_halfwidth(t)
    t = decompound_cjk(t)
    t = collapse_ws(t)
    return t


def fold(text: str) -> str:
    """大小写折叠 + 归一化，用于关键词匹配。"""
    return normalize_for_detect(text).lower()


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text or ""))


def truncate(text: str, n: int) -> str:
    if n <= 0 or len(text) <= n:
        return text
    return text[: n - 1] + "…"
