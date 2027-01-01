"""token 估算与预算算术。整数运算，不做浮点比较。"""

from __future__ import annotations

import math
import re

from .text import has_cjk

_ASCII_WORD = re.compile(r"[A-Za-z0-9_]+")
_CJK_CHAR = re.compile(r"[\u4e00-\u9fff]")

# 经验系数：中文约 1.6 字 / token，ASCII 约 4 字符 / token。
CJK_PER_TOKEN = 1.6
ASCII_PER_TOKEN = 4.0


def estimate(text: str) -> int:
    """向上取整的 token 估算。"""
    if not text:
        return 0
    cjk = len(_CJK_CHAR.findall(text))
    ascii_chars = len(text) - cjk
    total = cjk / CJK_PER_TOKEN + ascii_chars / ASCII_PER_TOKEN
    return int(math.ceil(total))


def estimate_steps(steps) -> int:
    from typing import Iterable

    total = 0
    for s in steps:
        total += estimate(str(getattr(s, "target", "") or ""))
        total += estimate(str(getattr(s, "value", "") or ""))
        total += 4  # 动作本身的固定开销
    return total


def fits(used: int, budget: int) -> bool:
    return used <= budget


def remaining(budget: int, used: int) -> int:
    return max(0, budget - used)


def share(budget: int, weights) -> list:
    """按权重切分预算，余数从前往后补，保证总和 == budget。"""
    ws = [max(0, int(w)) for w in weights]
    total = sum(ws)
    if total <= 0:
        return [0 for _ in ws]
    out = [budget * w // total for w in ws]
    rest = budget - sum(out)
    i = 0
    while rest > 0 and ws:
        if ws[i % len(ws)] > 0:
            out[i % len(ws)] += 1
            rest -= 1
        i += 1
        if i > budget + len(ws):
            break
    return out
