"""evict.overflow —— 上下文溢出兜底（四道防线的第 4 道）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

OVERFLOW_PATTERNS = (
    "context_length_exceeded",
    "maximum context length",
    "token limit",
    "too many tokens",
    "prompt is too long",
)


def is_overflow_error(err: Any) -> bool:
    """判断异常/字符串是不是「上下文溢出」类错误。"""
    s = str(err or "").lower()
    if not s:
        return False
    return any(p in s for p in OVERFLOW_PATTERNS)


@dataclass
class OverflowGuard:
    retry: int = 1
    attempts: int = 0
    recovered: bool = False
    history: List[Dict[str, Any]] = field(default_factory=list)

    def run(self, fn, compress_fn) -> Dict[str, Any]:
        """执行 fn；溢出则强制压缩一次并重试（最多 retry 次）。"""
        for attempt in range(self.retry + 1):
            self.attempts = attempt + 1
            try:
                return {"ok": True, "attempts": self.attempts, "result": fn()}
            except Exception as exc:
                if not is_overflow_error(exc) or attempt >= self.retry:
                    return {"ok": False, "attempts": self.attempts,
                            "error": str(exc)}
                self.recovered = True
                self.history.append({"attempt": attempt, "error": str(exc)})
                compress_fn()
        return {"ok": False, "attempts": self.attempts, "error": "unreachable"}


def recover_overflow(fn, compress_fn, retry: int = 1) -> Dict[str, Any]:
    return OverflowGuard(retry=retry).run(fn, compress_fn)
