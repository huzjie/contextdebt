"""领域模型：选择器、步骤、技能。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

# 步骤动作全集。白名单是安全边界：未知动作在解析阶段就被拒绝。
ACTIONS = (
    "goto",
    "click",
    "fill",
    "press",
    "select",
    "check",
    "uncheck",
    "hover",
    "scroll",
    "waitFor",
    "extract",
    "assert",
    "snapshot",
    "restore",
    "screenshot",
)

# 断言类型：存在 / 文本 / 可见 / 不可见 / 计数 / URL
ASSERT_TYPES = ("exists", "text", "visible", "hidden", "count", "url")

# 选择器策略：按优先级排列。priority 越大越优先；同分按字典序稳定排序。
SELECTOR_KINDS = ("css", "role", "label", "text", "testid", "nth")

_DEFAULT_PRIORITY = {"testid": 90, "role": 70, "label": 60, "css": 50,
                     "text": 40, "nth": 10}


@dataclass(frozen=True)
class Selector:
    kind: str
    value: str
    priority: int = 0
    name: str = ""

    def __post_init__(self) -> None:
        if self.kind not in SELECTOR_KINDS:
            raise ValueError("unknown selector kind: %s" % self.kind)
        # priority 缺省时按 kind 自动补：testid(90) > role(70) > label(60)
        # > css(50) > text(40) > nth(10)。
        # 不补的后果：显式构造 Selector("testid","x") 时 priority=0，
        # 和 Selector("css","#a") 同级 → 自愈链首项变成 css（最脆的那种）。
        if self.priority == 0:
            object.__setattr__(self, "priority", _DEFAULT_PRIORITY[self.kind])

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "value": self.value,
            "priority": self.priority,
            "name": self.name,
        }


@dataclass(frozen=True)
class Step:
    """一个技能步骤。id 由序号推出，保证回放时能定位。"""

    index: int
    action: str
    target: str = ""
    value: str = ""
    assertion: str = ""
    expect: str = ""
    selectors: Tuple[Selector, ...] = ()
    description: str = ""
    timeout_ms: int = 0
    destructive: bool = False
    debt: int = 0

    def __post_init__(self) -> None:
        if self.action not in ACTIONS:
            raise ValueError("unknown action: %s" % self.action)

    @property
    def sid(self) -> str:
        return "s%03d" % self.index

    def as_dict(self) -> dict:
        d: Dict[str, Any] = {
            "index": self.index,
            "sid": self.sid,
            "action": self.action,
        }
        if self.target:
            d["target"] = self.target
        if self.value:
            d["value"] = self.value
        if self.assertion:
            d["assertion"] = self.assertion
        if self.expect:
            d["expect"] = self.expect
        if self.description:
            d["description"] = self.description
        if self.timeout_ms:
            d["timeout_ms"] = self.timeout_ms
        if self.destructive:
            d["destructive"] = True
        if self.debt:
            d["debt"] = self.debt
        if self.selectors:
            d["selectors"] = [s.as_dict() for s in self.selectors]
        return d


@dataclass(frozen=True)
class Skill:
    name: str
    version: str
    summary: str = ""
    skills: Tuple[str, ...] = ()          # 技能声明的能力清单（供路由/授权）
    steps: Tuple[Step, ...] = ()
    tags: Tuple[str, ...] = ()
    origin: str = ""
    expires: str = ""
    debt_budget: int = 0

    @property
    def step_count(self) -> int:
        return len(self.steps)

    @property
    def actions(self) -> Tuple[str, ...]:
        seen: List[str] = []
        for s in self.steps:
            if s.action not in seen:
                seen.append(s.action)
        return tuple(seen)

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "summary": self.summary,
            "skills": list(self.skills),
            "tags": list(self.tags),
            "expires": self.expires,
            "debt_budget": self.debt_budget,
            "steps": [s.as_dict() for s in self.steps],
        }


@dataclass(frozen=True)
class CompiledStep:
    """选择器编译后的步骤：带自愈链。"""

    step: Step
    chain: Tuple[Selector, ...] = ()
    degraded: bool = False
    note: str = ""

    @property
    def has_chain(self) -> bool:
        return len(self.chain) > 1

    def as_dict(self) -> dict:
        return {
            "step": self.step.as_dict(),
            "chain": [s.as_dict() for s in self.chain],
            "degraded": self.degraded,
            "note": self.note,
        }
