"""策略：作用域白名单 + 条件开关。

策略是数据：`{"allow_hosts": [...], "block_actions": [...], "confirm": true}`
加载期校验键名（未知键直接报 ConfigError，避免「写了但没生效」）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..contract.errors import ConfigError

KNOWN_KEYS = (
    "allow_hosts",
    "deny_hosts",
    "block_actions",
    "confirm_actions",
    "confirm",
    "max_steps",
    "max_tokens",
    "block_on_poison",
    "fail_closed",
    "allow_schemes",
)


@dataclass
class Policy:
    allow_hosts: Tuple[str, ...] = ()
    deny_hosts: Tuple[str, ...] = ()
    block_actions: Tuple[str, ...] = ()
    confirm_actions: Tuple[str, ...] = ()
    confirm: bool = True
    max_steps: int = 200
    max_tokens: int = 20000
    block_on_poison: bool = True
    fail_closed: bool = True
    allow_schemes: Tuple[str, ...] = ("http", "https")
    name: str = "default"

    def host_allowed(self, host: str) -> bool:
        h = (host or "").lower()
        if not h:
            return False
        for pat in self.deny_hosts:
            if _host_match(pat, h):
                return False
        if not self.allow_hosts:
            return True
        return any(_host_match(p, h) for p in self.allow_hosts)

    def scheme_allowed(self, scheme: str) -> bool:
        return (scheme or "").lower() in {s.lower() for s in self.allow_schemes}

    def action_blocked(self, action: str) -> bool:
        return action in self.block_actions

    def needs_confirm(self, action: str, text: str = "") -> bool:
        if action in self.confirm_actions:
            return True
        if not self.confirm:
            return False
        low = (text or "").lower()
        return any(w in low for w in ("submit", "confirm", "pay", "checkout", "delete"))

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "allow_hosts": list(self.allow_hosts),
            "deny_hosts": list(self.deny_hosts),
            "block_actions": list(self.block_actions),
            "confirm_actions": list(self.confirm_actions),
            "confirm": self.confirm,
            "max_steps": self.max_steps,
            "max_tokens": self.max_tokens,
            "block_on_poison": self.block_on_poison,
            "fail_closed": self.fail_closed,
            "allow_schemes": list(self.allow_schemes),
        }


def _host_match(pattern: str, host: str) -> bool:
    p = (pattern or "").lower()
    if p in ("*", "**"):
        return True
    if p.startswith("*."):
        return host.endswith(p[1:]) or host == p[2:]
    return p == host


def load(data: Dict[str, Any], *, name: str = "default") -> Policy:
    if not isinstance(data, dict):
        raise ConfigError("策略必须是 JSON 对象")
    for k in data:
        if k not in KNOWN_KEYS:
            raise ConfigError("策略里有未知键: %s" % k)
    def _tuple(key):
        v = data.get(key) or []
        if isinstance(v, str):
            v = [v]
        return tuple(str(x) for x in v)
    return Policy(
        allow_hosts=_tuple("allow_hosts"),
        deny_hosts=_tuple("deny_hosts"),
        block_actions=_tuple("block_actions"),
        confirm_actions=_tuple("confirm_actions"),
        confirm=bool(data.get("confirm", True)),
        max_steps=int(data.get("max_steps", 200)),
        max_tokens=int(data.get("max_tokens", 20000)),
        block_on_poison=bool(data.get("block_on_poison", True)),
        fail_closed=bool(data.get("fail_closed", True)),
        allow_schemes=_tuple("allow_schemes") or ("http", "https"),
        name=name,
    )
