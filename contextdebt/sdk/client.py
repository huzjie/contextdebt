"""SDK：把编译 → 守卫 → 重放 → 回执 串成一行调用。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from ..backends.base import Backend
from ..backends.memory import MemoryBackend
from ..compile.gate import compile_skill
from ..guard.policy import Policy
from ..replay.engine import Engine, RunReport
from ..ledger import Ledger


@dataclass
class Outcome:
    report: RunReport
    ledger: Optional[Ledger] = None

    def as_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {"report": self.report.as_dict()}
        if self.ledger is not None:
            d["ledger"] = self.ledger.chain_status()
        return d


class Client:
    def __init__(self, backend: Optional[Backend] = None,
                 policy: Optional[Policy] = None) -> None:
        self.backend = backend or MemoryBackend()
        self.policy = policy or Policy()

    def run(self, skill_text: str, *, confirm: Optional[bool] = None,
            ledger_path: Optional[str] = None) -> Outcome:
        plan = compile_skill(skill_text)
        ledger = Ledger(ledger_path) if ledger_path else Ledger()
        eng = Engine(self.backend, self.policy, ledger)
        rep = eng.run(plan, confirm=confirm)
        return Outcome(rep, ledger)

    def check(self, text: str):
        from ..guard.engine import check_text
        return check_text(text)
