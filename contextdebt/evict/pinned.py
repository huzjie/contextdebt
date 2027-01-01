"""evict.pinned —— 钉住条目的保护规则（谁永远不能被逐出）。"""

from __future__ import annotations

from typing import Any, Iterable, List


def _kind(it: Any) -> str:
    return str(it.get("kind") if isinstance(it, dict) else getattr(it, "kind", ""))


def _pin(it: Any) -> bool:
    return bool(it.get("pin") if isinstance(it, dict) else getattr(it, "pin", False))


def is_protected(item: Any, protect_kinds: Iterable[str] = ("system", "user")) -> bool:
    if _pin(item):
        return True
    return _kind(item) in set(protect_kinds)


def protected_items(items: Iterable[Any], protect_kinds: Iterable[str] = ("system", "user")) -> List[Any]:
    return [i for i in (items or []) if is_protected(i, protect_kinds)]
