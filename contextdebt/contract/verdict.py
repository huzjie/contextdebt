"""四值裁决：allow / ask / deny / error。

合并律 ERROR > DENY > ASK > ALLOW。error 必须是独立的值：
把 error 并进 deny，会让「守卫自己坏了」这个信号消失，调用方无法
区分「策略禁止」和「守卫挂了」。ASK 默认 fail-closed（无人应答即拒）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

ALLOW = "allow"
ASK = "ask"
DENY = "deny"
ERROR = "error"

_ORDER = {ALLOW: 0, ASK: 1, DENY: 2, ERROR: 3}
_VALUES = (ALLOW, ASK, DENY, ERROR)


def is_valid(value: str) -> bool:
    return value in _ORDER


def rank(value: str) -> int:
    return _ORDER.get(value, 3)


def combine(*values: str) -> str:
    """严格合并：取最严者。"""
    best = ALLOW
    for v in values:
        if v not in _ORDER:
            return ERROR
        if _ORDER[v] > _ORDER[best]:
            best = v
    return best


def combine_all(values: Iterable[str]) -> str:
    vs: List[str] = list(values)
    if not vs:
        return ALLOW
    return combine(*vs)


def stricter(a: str, b: str) -> str:
    return combine(a, b)


def allows(value: str) -> bool:
    return value == ALLOW


def blocks(action_allowed: bool, verdict: str) -> bool:
    """在 fail-closed 语义下，最终是否可以继续执行。"""
    return allows(verdict) and action_allowed


@dataclass(frozen=True)
class Decision:
    """一次裁决结果。verdict 是现算的，不由调用方伪造。"""

    verdict: str
    reasons: tuple = ()
    rule: str = ""
    detail: str = ""

    def __post_init__(self) -> None:
        if self.verdict not in _ORDER:
            object.__setattr__(self, "verdict", ERROR)

    @property
    def allowed(self) -> bool:
        return self.verdict == ALLOW

    @property
    def blocked(self) -> bool:
        return not self.allowed

    def as_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "allowed": self.allowed,
            "rule": self.rule,
            "reasons": list(self.reasons),
            "detail": self.detail,
        }


def merge(decisions: Iterable["Decision"]) -> "Decision":
    ds = list(decisions)
    if not ds:
        return Decision(ALLOW, (), "", "")
    worst = max(ds, key=lambda d: rank(d.verdict))
    reasons: List[str] = []
    for d in ds:
        reasons.extend(d.reasons)
    return Decision(worst.verdict, tuple(reasons), worst.rule, worst.detail)
