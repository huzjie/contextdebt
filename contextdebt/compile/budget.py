"""预算：步骤数 / token 上限。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from ..contract.errors import BudgetError
from ..contract.tokens import estimate, estimate_steps


@dataclass(frozen=True)
class Budget:
    max_steps: int = 200
    max_tokens: int = 20000

    def check(self, steps) -> Tuple[bool, str]:
        st = list(steps)
        if len(st) > self.max_steps:
            return False, "步骤数 %d 超过上限 %d" % (len(st), self.max_steps)
        tok = estimate_steps(st)
        if tok > self.max_tokens:
            return False, "token 估算 %d 超过上限 %d" % (tok, self.max_tokens)
        return True, ""


def enforce(budget: Budget, steps) -> None:
    ok, why = budget.check(steps)
    if not ok:
        raise BudgetError(why)


def usage(steps) -> dict:
    st = list(steps)
    return {
        "steps": len(st),
        "tokens": estimate_steps(st),
    }
