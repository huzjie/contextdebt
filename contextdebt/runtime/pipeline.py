"""端到端管道：一份 SKILL.md + 一个站点 → 编译 → 守卫 → 重放 → 回执。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..backends.base import Backend
from ..backends.memory import MemoryBackend
from ..compile.gate import Plan, compile_skill
from ..guard.engine import check_text
from ..guard.policy import Policy
from ..replay.engine import Engine, RunReport
from ..ledger import Ledger


@dataclass
class PipelineResult:
    plan: Plan
    report: RunReport
    ledger: Ledger
    page_checks: List[Dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "plan": self.plan.as_dict(),
            "report": self.report.as_dict(),
            "ledger": self.ledger.chain_status(),
            "page_checks": self.page_checks,
        }


def run_pipeline(text: str, site: Optional[Dict[str, Any]] = None, *,
                 policy: Optional[Policy] = None,
                 backend: Optional[Backend] = None,
                 confirm: Optional[bool] = None,
                 ledger_path: Optional[str] = None) -> PipelineResult:
    plan = compile_skill(text)
    be = backend or MemoryBackend(site or {"pages": {}})
    ledger = Ledger(ledger_path) if ledger_path else Ledger()
    pol = policy or Policy()
    eng = Engine(be, pol, ledger)
    rep = eng.run(plan, confirm=confirm)
    # 页面内容守卫：跑完后把页面文本整体扫一遍（间接注入检测）
    checks: List[Dict[str, Any]] = []
    try:
        snap = be.snapshot()
        if snap.text:
            dec = check_text(snap.text)
            checks.append({"at": snap.url, "verdict": dec.verdict,
                           "rule": dec.rule, "reasons": list(dec.reasons)})
    except Exception as exc:
        checks.append({"at": "", "verdict": "error", "rule": "GUARD",
                       "reasons": [str(exc)]})
    return PipelineResult(plan, rep, ledger, checks)
