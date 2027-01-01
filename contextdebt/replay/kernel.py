"""重放内核：把计划丢进去，返回结构化回执。

与 engine 的区别：kernel 只负责「编排」——调 guard、调 backend、
写账本、抽错误处理；engine 是单步执行器。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..backends.base import Backend
from ..compile.gate import Plan
from ..contract.canonical import digest
from ..guard.policy import Policy
from ..ledger import Ledger
from .engine import Engine, RunReport


def replay(plan: Plan, backend: Backend, *, policy: Optional[Policy] = None,
           ledger: Optional[Ledger] = None, confirm: Optional[bool] = None) -> RunReport:
    eng = Engine(backend, policy, ledger)
    return eng.run(plan, confirm=confirm)


def replay_skill(plan: Plan, backend: Backend, **kw) -> RunReport:
    return replay(plan, backend, **kw)


def digest_report(rep: RunReport) -> str:
    """回执摘要（不含时间字段，保证可复现）。"""
    payload = {
        "skill": rep.skill,
        "plan_digest": rep.plan_digest,
        "steps": [{k: v for k, v in s.as_dict().items() if k != "elapsed_ms"}
                  for s in rep.steps],
    }
    return digest(payload)


def failures(rep: RunReport) -> List[Dict[str, Any]]:
    return [s.as_dict() for s in rep.steps if s.status != "ok"]
