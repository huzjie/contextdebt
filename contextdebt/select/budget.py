"""select.budget —— 预算装配：装得下的才装，装不下的要「可见」。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..contract.tokens import estimate


@dataclass
class Packed:
    kept: List[Any] = field(default_factory=list)
    dropped: List[Any] = field(default_factory=list)
    omitted: int = 0
    tokens: int = 0
    budget: int = 0

    @property
    def fits(self) -> bool:
        return self.tokens <= self.budget

    def as_dict(self) -> Dict[str, Any]:
        return {"kept": [getattr(i, "id", i) for i in self.kept],
                "dropped": [getattr(i, "id", i) for i in self.dropped],
                "omitted": self.omitted, "tokens": self.tokens,
                "budget": self.budget}


class BudgetPacker:
    """装配：按原顺序遍历，装得下就装，装不下就丢并记进 omitted（必须可见）。

    策略：贪心按序；当按序配不完整时（典型：大块在前把小块挤掉），
    退化为「先小后大」的首次适配（First-Fit）—— 这样 250 预算面对
    [100,100,100] 能装下 2 条而不是 1 条。两种策略择结果 token 更多者。
    """

    def __init__(self, budget: int) -> None:
        self.budget = max(0, int(budget))

    def _greedy(self, items: List[Any], tlist: List[int]) -> Tuple[List[Any], List[Any], int]:
        kept, dropped = [], []
        used = 0
        for it, t in zip(items, tlist):
            if used + t <= self.budget:
                kept.append(it)
                used += t
            else:
                dropped.append(it)
        return kept, dropped, used

    def _first_fit(self, items: List[Any], tlist: List[int]) -> Tuple[List[Any], List[Any], int]:
        order = sorted(range(len(items)), key=lambda i: tlist[i])
        keep_idx = set()
        used = 0
        for i in order:
            if used + tlist[i] <= self.budget:
                keep_idx.add(i)
                used += tlist[i]
        kept = [items[i] for i in range(len(items)) if i in keep_idx]
        dropped = [items[i] for i in range(len(items)) if i not in keep_idx]
        return kept, dropped, used

    def pack(self, items: Iterable[Any],
             tokens_of=None) -> Packed:
        if tokens_of is None:
            def tokens_of(it):
                if isinstance(it, dict):
                    return int(it.get("tokens", estimate(str(it))))
                return int(getattr(it, "tokens", estimate(str(it))))
        toks = tokens_of
        rows = list(items or [])
        tlist = [max(0, int(toks(it))) for it in rows]
        g = self._greedy(rows, tlist)
        f = self._first_fit(rows, tlist)
        best = g if g[2] >= f[2] else f
        kept, dropped, used = best
        return Packed(kept=kept, dropped=dropped, omitted=len(dropped),
                      tokens=used, budget=self.budget)


def pack_with_budget(items: Iterable[Any], budget: int) -> Packed:
    return BudgetPacker(budget).pack(items)
