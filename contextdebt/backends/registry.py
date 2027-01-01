"""后端注册表：名称 → 工厂。

`memory` 永远可用；`playwright` / `http` 按需导入（延迟导入，
保证没装 playwright 也能跑全部核心逻辑）。
"""

from __future__ import annotations

from typing import Any, Callable, Dict

from ..contract.errors import BackendError
from .base import Backend
from .memory import MemoryBackend

_REGISTRY: Dict[str, Callable[..., Backend]] = {
    "memory": lambda **kw: MemoryBackend(**kw),
}


def register(name: str, factory: Callable[..., Backend]) -> None:
    _REGISTRY[name] = factory


def names():
    return sorted(_REGISTRY)


def get(name: str, **kw: Any) -> Backend:
    key = (name or "memory").strip().lower()
    if key == "playwright":
        from .playwright_backend import PlaywrightBackend
        return PlaywrightBackend(**kw)
    if key == "http":
        from .http_backend import HttpBackend
        url = kw.pop("base_url", "")
        if not url:
            raise BackendError("http 后端需要 base_url")
        return HttpBackend(url, **kw)
    if key in _REGISTRY:
        return _REGISTRY[key](**kw)
    raise BackendError("未知后端: %s（可用: %s）" % (name, ", ".join(names())))
