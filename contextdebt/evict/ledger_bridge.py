"""evict.ledger_bridge —— 把逐出/压缩动作接进哈希链账本（审计桥）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def record_eviction(ledger, *, id: str, tokens: int = 0,
                    reason: str = "", now: Optional[float] = None) -> Dict[str, Any]:
    """往账本记一条「逐出」记录。"""
    if ledger is None:
        return {"recorded": False, "reason": "no ledger"}
    e = ledger.extend("evict", id, digest="", verdict="allow",
                      tokens=int(tokens), extra={"reason": reason},
                      ts=now)
    return {"recorded": True, "seq": e.seq, "entry_hash": e.entry_hash}


def record_compression(ledger, *, scope: str, before: int, after: int,
                       now: Optional[float] = None,
                       verdict: str = "allow") -> Dict[str, Any]:
    """往账本记一条「压缩」记录（tokens 字段记回收量）。"""
    if ledger is None:
        return {"recorded": False, "reason": "no ledger"}
    e = ledger.extend("compress", scope, digest="",
                      verdict=verdict, tokens=max(0, before - after),
                      extra={"before": int(before), "after": int(after)},
                      ts=now)
    return {"recorded": True, "seq": e.seq, "entry_hash": e.entry_hash}
