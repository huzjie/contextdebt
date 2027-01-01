"""ops.restart —— 重启恢复：从操作日志恢复债表（时间旅行）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..debt.store import DebtStore


@dataclass
class RestartResult:
    ok: bool = True
    version: int = 0
    live: int = 0
    tokens: int = 0
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "version": self.version,
                "live": self.live, "tokens": self.tokens, "detail": self.detail}


def recover_after_restart(path: str) -> RestartResult:
    """模拟进程重启：重新打开操作日志，恢复最新状态。"""
    try:
        store = DebtStore(path)
        live = store.live()
        return RestartResult(True, store.version(), len(live),
                             sum(i.tokens for i in live))
    except Exception as exc:
        return RestartResult(False, 0, 0, 0, str(exc))


def replay_to(path: str, version: int) -> List[Dict[str, Any]]:
    """回放到指定版本，返回该版本的存活条目（审计用）。"""
    store = DebtStore(path)
    st = store.state(version)
    return [st[k].as_dict() for k in sorted(st, key=lambda x: st[x].seq)
            if not st[k].meta.get("evicted")]
