"""evict.rollback —— 回滚到某个快照 / 指标变差时自动回滚。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .snapshot import Snapshot


@dataclass
class RollbackResult:
    ok: bool
    to_version: int
    restored: int
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "to_version": self.to_version,
                "restored": self.restored, "detail": self.detail}


def rollback_to(store, snapshot: Snapshot) -> RollbackResult:
    """把 store 的当前状态回到 snapshot。

    做法：对当前仍存活的条目逐个发 evict/revive 对齐快照的「存活集合」。
    不删数据（操作日志只追加），因此可以反复来回。
    """
    try:
        snap_alive = {}
        for d in snapshot.items:
            if hasattr(d, "as_dict"):
                d = d.as_dict()
            meta = dict(d.get("meta") or {})
            if not meta.get("evicted"):
                snap_alive[str(d.get("id"))] = True
        cur = store.state()
        restored = 0
        for iid, it in cur.items():
            was_alive = iid in snap_alive
            now_alive = not it.meta.get("evicted")
            if was_alive and not now_alive:
                store.revive(iid)
                restored += 1
            elif now_alive and not was_alive:
                store.evict(iid)
                restored += 1
        return RollbackResult(True, snapshot.version, restored)
    except Exception as exc:
        return RollbackResult(False, snapshot.version, 0, str(exc))


def rollback_if_metrics_worse(store, snapshot: Snapshot,
                              before: Dict[str, float],
                              after: Dict[str, float],
                              key: str = "snr") -> Dict[str, Any]:
    """压缩后的指标变差了就回滚。返回 {rolled_back, result}。"""
    b = float(before.get(key, 0.0))
    a = float(after.get(key, 0.0))
    if a + 1e-9 < b:
        rr = rollback_to(store, snapshot)
        return {"rolled_back": True, "result": rr.as_dict(),
                "reason": "%s 从 %.4f 降到 %.4f" % (key, b, a)}
    return {"rolled_back": False, "result": None,
            "reason": "%s 未变差（%.4f -> %.4f）" % (key, b, a)}
