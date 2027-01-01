"""scheduler.planner —— 压缩计划（五步：截断 → 卸载 → 摘要 → 压缩 → 溢出兜底）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..contract.verdict import ALLOW, ASK, DENY
from ..debt.engine import CompactionPlan, decide_compaction
from .policies import SchedulerPolicy
from .watermark import make_watermark


@dataclass
class CompactionPlanV2:
    policy: SchedulerPolicy
    used: int
    level: str
    steps: List[str] = field(default_factory=list)
    evict: List[Any] = field(default_factory=list)
    keep: List[Any] = field(default_factory=list)
    verdict: str = ALLOW
    reasons: List[str] = field(default_factory=list)

    @property
    def needed(self) -> bool:
        return self.verdict != ALLOW

    def as_dict(self) -> Dict[str, Any]:
        return {
            "used": self.used, "level": self.level,
            "steps": list(self.steps),
            "evict_ids": [getattr(i, "id", i) for i in self.evict],
            "keep_ids": [getattr(i, "id", i) for i in self.keep],
            "verdict": self.verdict, "reasons": list(self.reasons),
        }


def plan_compaction(live: List[Any], now: float,
                    policy: Optional[SchedulerPolicy] = None) -> CompactionPlanV2:
    """给定当前存活条目，算出一次压缩计划。"""
    from ..debt.model import DebtScope

    pol = policy or SchedulerPolicy()
    total = sum(int(getattr(i, "tokens", 0) or 0) for i in live)
    wm = make_watermark(pol)
    level = wm.level(total)
    plan = CompactionPlanV2(policy=pol, used=total, level=level)

    if level in ("safe", "warn"):
        plan.verdict = ALLOW
        plan.keep = list(live)
        return plan

    # 需要压缩：构造债域（预算 = 目标水位），复用 debt 引擎的裁决
    scope = DebtScope(name=pol.name, budget=int(pol.budget * pol.target),
                      max_evict_ratio=pol.max_evict_ratio)
    cp: CompactionPlan = decide_compaction(list(live), now, scope)
    plan.evict = list(cp.evict)
    plan.keep = list(cp.keep)
    plan.verdict = cp.verdict
    plan.reasons = list(cp.reasons)
    if cp.verdict == ASK:
        plan.steps = [
            "1. truncate 参数截断（阈值 %d）" % pol.truncate_at,
            "2. evict 大工具结果卸载（阈值 %d）" % pol.evict_at,
            "3. summary 对话前缀摘要（keep_tail=%d）" % pol.keep_tail,
            "4. compress 逐出 %d 条" % len(cp.evict),
            "5. overflow 溢出兜底（重试一次）",
        ]
    return plan
