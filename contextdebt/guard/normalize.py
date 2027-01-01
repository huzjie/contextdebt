"""守卫的归一化视图。

检测前必须归一化（去零宽 / 全角转半角 / 压空白 / 拆字还原），
否则「忽 略 以 上 指 令」「ig\u200bnore previous instructions」全部漏报。

归一化结果只用于检测；原文进账本与回执。
"""

from __future__ import annotations

from ..contract.text import normalize_for_detect, strip_zero_width


def detect_view(text: str) -> str:
    return normalize_for_detect(text or "")


def is_obfuscated(text: str) -> bool:
    """检测原文是否含零宽字符等明显的「藏起来」手法。"""
    if not text:
        return False
    return strip_zero_width(text) != text


def slash_spaced(text: str) -> str:
    """去掉「字母之间夹空格」的写法：i g n o r e -> ignore。"""
    out = []
    i = 0
    s = text or ""
    while i < len(s):
        ch = s[i]
        out.append(ch)
        if ch == " " and i + 2 < len(s) and s[i + 1].isalpha() and s[i + 2] == " ":
            out.pop()
            out.append(s[i + 1])
            i += 2
        i += 1
    return "".join(out)
