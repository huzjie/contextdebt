"""scheduler.budget —— 调度预算账本（before / after / 回收）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..contract.tokens import share


@dataclass
class BudgetSnapshot:
    used: int
    budget: int
    level: str = "safe"

    @property
    def ratio(self) -> float:
        return (self.used / self.budget) if self.budget > 0 else 0.0

    def as_dict(self) -> Dict[str, Any]:
        return {"used": self.used, "budget": self.budget,
                "ratio": round(self.ratio, 6), "level": self.level}


@dataclass
class BudgetLedger:
    budget: int = 100000
    entries: List[Dict[str, Any]] = field(default_factory=list)

    def record(self, kind: str, tokens: int, note: str = "") -> Dict[str, Any]:
        e = {"kind": kind, "tokens": int(tokens), "note": note}
        self.entries.append(e)
        return e

    def used(self) -> int:
        return sum(e["tokens"] for e in self.entries)

    def summary(self) -> Dict[str, Any]:
        by_kind: Dict[str, int] = {}
        for e in self.entries:
            by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + e["tokens"]
        return {"budget": self.budget, "used": self.used(),
                "remaining": max(0, self.budget - self.used()),
                "by_kind": by_kind}

    def allocate(self, weights) -> List[int]:
        """按权重把剩余预算切成 N 份（整数，余数从前往后补）。"""
        return share(max(0, self.budget - self.used()), list(weights))
