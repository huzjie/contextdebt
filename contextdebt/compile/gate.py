"""编译门：编译 + 校验，产出可执行计划。

门是纯函数：同样输入永远产出同样的 plan（plan 带 digest）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..contract.canonical import digest
from ..contract.errors import SpecError
from ..contract.models import CompiledStep, Skill
from ..selectors import compile as sel_compile
from . import budget as budget_mod
from .skill_compiler import compile_text


@dataclass
class Plan:
    skill: Skill
    compiled: List[CompiledStep]
    budget: budget_mod.Budget
    warnings: List[str] = field(default_factory=list)

    @property
    def digest(self) -> str:
        return digest(self.as_dict())

    def as_dict(self) -> Dict[str, Any]:
        return {
            "skill": self.skill.as_dict(),
            "compiled": [c.as_dict() for c in self.compiled],
            "budget": {"max_steps": self.budget.max_steps,
                       "max_tokens": self.budget.max_tokens},
            "warnings": list(self.warnings),
        }


def compile_skill(text: str, *, origin: str = "",
                  max_steps: int = 200, max_tokens: int = 20000) -> Plan:
    skill = compile_text(text, origin=origin)
    b = budget_mod.Budget(max_steps, max_tokens)
    budget_mod.enforce(b, skill.steps)
    compiled = sel_compile.compile_steps(list(skill.steps))
    warnings = _warnings(compiled)
    return Plan(skill, compiled, b, warnings)


def _warnings(compiled: List[CompiledStep]) -> List[str]:
    out: List[str] = []
    for c in compiled:
        if c.step.action in ("click", "fill", "select", "check", "uncheck",
                             "press", "hover") and not c.chain:
            out.append("%s 是交互动作但没有选择器" % c.step.sid)
        if not c.chain and c.step.action not in ("goto", "waitFor", "extract",
                                                 "assert", "snapshot", "restore",
                                                 "screenshot"):
            out.append("%s 缺少目标定位方式" % c.step.sid)
    return out
