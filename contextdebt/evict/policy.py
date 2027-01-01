"""evict.policy —— 逐出政策（数据化配置，未知键直接报 ConfigError）。

与 guard/policy.py 同一个哲学：政策是数据不是代码，写了但没生效
是最糟的 bug，所以加载期就把键名校验清楚。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from ..contract.errors import ConfigError

KNOWN_KEYS = (
    "budget",
    "keep_messages",
    "trigger_messages",
    "trigger_tokens",
    "max_evict_ratio",
    "half_life",
    "truncate_threshold",
    "evict_threshold",
    "overflow_retry",
    "protect",
    "require_summary",
)


@dataclass
class EvictPolicy:
    budget: int = 0
    keep_messages: int = 10
    trigger_messages: int = 30
    trigger_tokens: int = 0
    max_evict_ratio: float = 1.0
    half_life: float = 0.0
    truncate_threshold: int = 4000
    evict_threshold: int = 8000
    overflow_retry: int = 1
    protect: Tuple[str, ...] = ("system", "user")
    require_summary: bool = True
    name: str = "default"

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name, "budget": self.budget,
            "keep_messages": self.keep_messages,
            "trigger_messages": self.trigger_messages,
            "trigger_tokens": self.trigger_tokens,
            "max_evict_ratio": self.max_evict_ratio,
            "half_life": self.half_life,
            "truncate_threshold": self.truncate_threshold,
            "evict_threshold": self.evict_threshold,
            "overflow_retry": self.overflow_retry,
            "protect": list(self.protect),
            "require_summary": self.require_summary,
        }


def load_policy(data: Dict[str, Any], *, name: str = "default") -> EvictPolicy:
    if not isinstance(data, dict):
        raise ConfigError("逐出政策必须是 JSON 对象")
    for k in data:
        if k not in KNOWN_KEYS:
            raise ConfigError("逐出政策里有未知键: %s" % k)
    return EvictPolicy(
        budget=int(data.get("budget", 0)),
        keep_messages=int(data.get("keep_messages", 10)),
        trigger_messages=int(data.get("trigger_messages", 30)),
        trigger_tokens=int(data.get("trigger_tokens", 0)),
        max_evict_ratio=float(data.get("max_evict_ratio", 1.0)),
        half_life=float(data.get("half_life", 0.0)),
        truncate_threshold=int(data.get("truncate_threshold", 4000)),
        evict_threshold=int(data.get("evict_threshold", 8000)),
        overflow_retry=int(data.get("overflow_retry", 1)),
        protect=tuple(str(x) for x in (data.get("protect") or ("system", "user"))),
        require_summary=bool(data.get("require_summary", True)),
        name=name,
    )
