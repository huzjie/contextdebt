"""scheduler.executor —— 执行压缩计划（逐出 + 记账 + 审计）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..evict.ledger_bridge import record_compression, record_eviction
from .planner import CompactionPlanV2, plan_compaction
from .policies import SchedulerPolicy


@dataclass
class ExecutionResult:
    applied: bool = False
    evicted: List[str] = field(default_factory=list)
    tokens_before: int = 0
    tokens_after: int = 0
    verdict: str = "allow"
    reasons: List[str] = field(default_factory=list)

    @property
    def reclaimed(self) -> int:
        return max(0, self.tokens_before - self.tokens_after)

    def as_dict(self) -> Dict[str, Any]:
        return {"applied": self.applied, "evicted": list(self.evicted),
                "tokens_before": self.tokens_before,
                "tokens_after": self.tokens_after,
                "reclaimed": self.reclaimed, "verdict": self.verdict,
                "reasons": list(self.reasons)}


def execute_plan(store, plan: CompactionPlanV2, *,
                 ledger=None, now: float = 0.0) -> ExecutionResult:
    """把 plan 里的 evict 落到 store 上，并把动作记进账本。"""
    es = ExecutionResult(tokens_before=plan.used, verdict=plan.verdict,
                         reasons=list(plan.reasons))
    if plan.verdict != "ask":
        es.tokens_after = plan.used
        return es
    evicted_ids: List[str] = []
    for it in plan.evict:
        iid = getattr(it, "id", None) or (it.get("id") if isinstance(it, dict) else None)
        if not iid:
            continue
        store.evict(str(iid))
        evicted_ids.append(str(iid))
        record_eviction(ledger, id=str(iid), tokens=int(getattr(it, "tokens", 0) or 0),
                        reason="; ".join(plan.reasons), now=now) if ledger is not None else None
    es.applied = bool(evicted_ids)
    es.evicted = evicted_ids
    es.tokens_after = store.total_tokens()
    if ledger is not None:
        record_compression(ledger, scope=plan.policy.name,
                          before=es.tokens_before, after=es.tokens_after,
                          now=now, verdict=plan.verdict)
    return es
