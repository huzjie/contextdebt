"""backends —— 6 层：浏览器后端协议与实现（memory / playwright / http）。"""

from .base import Backend, PageState
from .memory import MemoryBackend
from .registry import get, names, register

__all__ = ["Backend", "MemoryBackend", "PageState", "get", "names", "register"]
