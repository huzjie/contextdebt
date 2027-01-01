"""选择器自愈链。

一个目标元素往往有多个可用定位方式（testid > role > label > css > text > nth）。
把「可能能用」的定位方式按优先级排成链，主选择器失效时依次降级 ——
这就是浏览器自动化里「页面改版就全挂」的解法。

链的生成规则（写进文档）：
  * testid 优先（最稳，且不易因文案改动而失效）
  * role / label 次之（可读性强，但受国际化影响）
  * css 再次（脆弱，但调用方明确指定了）
  * text 最末（最易受改版影响）
  * nth 只在没有任何其他候选时兜底
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from ..contract.models import Selector


def build(step) -> List[Selector]:
    """把一个步骤的显式选择器排成自愈链。"""
    explicit = list(step.selectors or [])
    if not explicit:
        return []
    return sorted(explicit, key=lambda s: (-s.priority, s.kind, s.value))


def primary(chain: Sequence[Selector]) -> Optional[Selector]:
    return chain[0] if chain else None


def fallback_order(chain: Sequence[Selector]) -> List[str]:
    return [fallback_key(s) for s in chain]


def fallback_key(s: Selector) -> str:
    if s.kind == "role":
        return "role:%s" % s.value + ("[%s]" % s.name if s.name else "")
    if s.kind == "label":
        return "label:%s" % s.value
    if s.kind == "text":
        return "text:%s" % s.value
    if s.kind == "testid":
        return "testid:%s" % s.value
    if s.kind == "nth":
        return "nth:%s" % s.value
    return "css:%s" % s.value


def degraded(chain: Sequence[Selector], index: int) -> bool:
    return index > 0 and len(chain) > 1


def describe(chain: Sequence[Selector]) -> str:
    if not chain:
        return "（无选择器）"
    return " → ".join("%s(%d)" % (fallback_key(s), s.priority) for s in chain)
