"""scheduler.policies —— 调度政策（数据化）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict

from ..contract.errors import ConfigError

PRESETS: Dict[str, Dict[str, Any]] = {
    "default": {"budget": 100000, "trigger": 0.80, "target": 0.60,
                "max_evict_ratio": 1.0, "align": 4, "keep_tail": 10,
                "truncate_at": 4000, "evict_at": 8000},
    "aggressive": {"budget": 40000, "trigger": 0.70, "target": 0.50,
                   "max_evict_ratio": 0.6, "align": 4, "keep_tail": 6,
                   "truncate_at": 1500, "evict_at": 2500},
    "conservative": {"budget": 200000, "trigger": 0.90, "target": 0.70,
                     "max_evict_ratio": 0.3, "align": 8, "keep_tail": 20,
                     "truncate_at": 8000, "evict_at": 16000},
    "readonly": {"budget": 60000, "trigger": 0.85, "target": 0.65,
                 "max_evict_ratio": 0.25, "align": 4, "keep_tail": 8,
                 "truncate_at": 2000, "evict_at": 4000},
    "tiny": {"budget": 8000, "trigger": 0.75, "target": 0.55,
             "max_evict_ratio": 0.8, "align": 4, "keep_tail": 3,
             "truncate_at": 500, "evict_at": 800},
}


@dataclass(frozen=True)
class SchedulerPolicy:
    name: str = "default"
    budget: int = 100000
    trigger: float = 0.80
    target: float = 0.60
    max_evict_ratio: float = 1.0
    align: int = 4
    keep_tail: int = 10
    truncate_at: int = 4000
    evict_at: int = 8000

    def __post_init__(self) -> None:
        if self.budget <= 0:
            raise ConfigError("budget 必须 > 0")
        if not (0 < self.target <= self.trigger <= 1.0):
            raise ConfigError("要求 0 < target <= trigger <= 1，当前 %s/%s"
                              % (self.target, self.trigger))
        if self.align <= 0:
            raise ConfigError("align 必须 > 0")

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name, "budget": self.budget, "trigger": self.trigger,
            "target": self.target, "max_evict_ratio": self.max_evict_ratio,
            "align": self.align, "keep_tail": self.keep_tail,
            "truncate_at": self.truncate_at, "evict_at": self.evict_at,
        }


def default_policy() -> SchedulerPolicy:
    return SchedulerPolicy(**PRESETS["default"])


def policy_named(name: str) -> SchedulerPolicy:
    if name not in PRESETS:
        raise KeyError("unknown scheduler policy: %s" % name)
    return SchedulerPolicy(name=name, **PRESETS[name])
