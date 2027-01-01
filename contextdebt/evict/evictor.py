"""evict.evictor —— 大工具结果卸载（四道防线的第 2 道）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


def _tokens(it: Any) -> int:
    if isinstance(it, dict):
        return int(it.get("tokens", 0) or 0)
    return int(getattr(it, "tokens", 0) or 0)


def _id(it: Any) -> str:
    if isinstance(it, dict):
        return str(it.get("id", ""))
    return str(getattr(it, "id", ""))


@dataclass
class EvictionPlan:
    evict: List[Any] = field(default_factory=list)
    keep: List[Any] = field(default_factory=list)
    reclaimed: int = 0
    reasons: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {"evict": [_id(i) for i in self.evict],
                "keep": [_id(i) for i in self.keep],
                "reclaimed": self.reclaimed, "reasons": list(self.reasons)}


class Evictor:
    """按阈值逐出「太大的」条目。"""

    def __init__(self, threshold: int = 8000, max_evict: int = 0) -> None:
        self.threshold = threshold
        self.max_evict = max_evict

    def any_tool(self, items: List[Any]) -> bool:
        for it in items or []:
            k = it.get("kind") if isinstance(it, dict) else getattr(it, "kind", "")
            if k == "tool" and _tokens(it) > self.threshold:
                return True
        return False

    def plan(self, items: List[Any]) -> EvictionPlan:
        """把超过阈值的 tool 条目逐出；pin 的条目不逐出。"""
        evict: List[Any] = []
        keep: List[Any] = []
        reclaimed = 0
        for it in items or []:
            k = it.get("kind") if isinstance(it, dict) else getattr(it, "kind", "")
            pinned = bool(it.get("pin")) if isinstance(it, dict) else bool(getattr(it, "pin", False))
            if k == "tool" and not pinned and _tokens(it) > self.threshold:
                evict.append(it)
                reclaimed += _tokens(it)
            else:
                keep.append(it)
        if self.max_evict and len(evict) > self.max_evict:
            # 逐出最「不值钱」的（按 tokens 从小到大挤出去）——保留大块头先？
            # 真实策略：只逐出最大的几块，因为它们最占预算。
            evict_sorted = sorted(evict, key=lambda i: -_tokens(i))
            evict = evict_sorted[: self.max_evict]
            keep = [i for i in items if i not in evict]
            reclaimed = sum(_tokens(i) for i in evict)
        reasons = []
        if evict:
            reasons.append("逐出 %d 条超阈值工具结果，回收 %d token" % (len(evict), reclaimed))
        return EvictionPlan(evict=evict, keep=keep, reclaimed=reclaimed, reasons=reasons)

    def apply(self, store, now: float = 0.0) -> EvictionPlan:
        """对 DebtStore 执行卸载。"""
        items = store.live()
        p = self.plan(items)
        for it in p.evict:
            store.evict(_id(it))
        return p
