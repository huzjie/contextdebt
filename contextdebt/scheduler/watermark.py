"""scheduler.watermark —— 水位线与切点对齐（对齐 4 的倍数利于前缀缓存）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .policies import SchedulerPolicy


def align_down(n: int, align: int) -> int:
    """向下对齐到 align 的倍数（n<align 时返回 0）。"""
    if align <= 0:
        return n
    return (max(0, n) // align) * align


def align_up(n: int, align: int) -> int:
    if align <= 0:
        return n
    return ((max(0, n) + align - 1) // align) * align


@dataclass(frozen=True)
class Watermark:
    budget: int
    trigger: int
    target: int

    def level(self, used: int) -> str:
        if used >= self.budget:
            return "over"
        if used >= self.trigger:
            return "trigger"
        if used >= self.target:
            return "warn"
        return "safe"

    def headroom(self, used: int) -> int:
        return max(0, self.budget - used)

    def as_dict(self) -> Dict[str, Any]:
        return {"budget": self.budget, "trigger": self.trigger,
                "target": self.target}


def crossings(policy: SchedulerPolicy, used: int) -> List[str]:
    """返回已跨越的水位线名字列表（安全 → warn → trigger → over）。"""
    out: List[str] = []
    if used >= policy.budget:
        out.append("over")
    if used >= int(policy.budget * policy.trigger):
        out.append("trigger")
    if used >= int(policy.budget * policy.target):
        out.append("warn")
    return out


def next_watermark(policy: SchedulerPolicy, used: int) -> Optional[str]:
    if used >= policy.budget:
        return None
    if used >= int(policy.budget * policy.trigger):
        return "over"
    if used >= int(policy.budget * policy.target):
        return "trigger"
    return "warn"


def make_watermark(policy: SchedulerPolicy) -> Watermark:
    return Watermark(
        budget=policy.budget,
        trigger=int(policy.budget * policy.trigger),
        target=int(policy.budget * policy.target),
    )
