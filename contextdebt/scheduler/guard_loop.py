"""scheduler.guard_loop —— 调度循环：反复压缩直到降到目标水位线。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..contract.verdict import ALLOW, DENY
from .executor import ExecutionResult, execute_plan
from .planner import plan_compaction
from .policies import SchedulerPolicy


@dataclass
class GuardLoopResult:
    iterations: int = 0
    results: List[ExecutionResult] = field(default_factory=list)
    final_verdict: str = ALLOW
    stopped: str = "done"
    tokens_after: int = 0

    @property
    def reclaimed(self) -> int:
        return sum(r.reclaimed for r in self.results)

    def as_dict(self) -> Dict[str, Any]:
        return {"iterations": self.iterations,
                "results": [r.as_dict() for r in self.results],
                "final_verdict": self.final_verdict,
                "stopped": self.stopped,
                "tokens_after": self.tokens_after,
                "reclaimed": self.reclaimed}


def run_guard_loop(store, now: float,
                   policy: Optional[SchedulerPolicy] = None,
                   *, ledger=None, max_iterations: int = 8) -> GuardLoopResult:
    """反复「计划 → 执行」直到水位线回到 target 以下，或无可逐出。

    防死循环：最多 max_iterations 轮；每轮至少逐出一条才继续。
    """
    pol = policy or SchedulerPolicy()
    out = GuardLoopResult()
    for i in range(max_iterations):
        out.iterations = i + 1
        live = store.live()
        plan = plan_compaction(live, now, pol)
        if plan.verdict == ALLOW:
            out.stopped = "below_target"
            out.final_verdict = ALLOW
            break
        if plan.verdict == DENY:
            out.stopped = "denied"
            out.final_verdict = DENY
            out.results.append(ExecutionResult(tokens_before=plan.used,
                                               tokens_after=plan.used,
                                               verdict=DENY,
                                               reasons=list(plan.reasons)))
            break
        res = execute_plan(store, plan, ledger=ledger, now=now)
        out.results.append(res)
        if not res.evicted:
            out.stopped = "no_evictable"
            break
        if store.total_tokens() <= int(pol.budget * pol.target):
            out.stopped = "target_reached"
            out.final_verdict = ALLOW
            break
    else:
        out.stopped = "max_iterations"
    out.tokens_after = store.total_tokens()
    if out.final_verdict == ALLOW and out.stopped in ("target_reached", "below_target"):
        out.final_verdict = ALLOW
    return out
