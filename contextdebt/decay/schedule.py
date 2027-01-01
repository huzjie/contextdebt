"""decay.schedule —— 到期调度：谁先过期、下一个到期几点。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .model import DecayCurve, expiry_of, is_expired


@dataclass
class ExpirySchedule:
    rows: List[Dict[str, Any]] = field(default_factory=list)
    expires: int = 0
    next_at: Optional[float] = None

    def as_dict(self) -> Dict[str, Any]:
        return {"rows": self.rows, "expires": self.expires,
                "next_at": self.next_at}


def next_expiry(now: float, rows: List[Dict[str, Any]]) -> Optional[float]:
    future = [r["at"] for r in rows if r["at"] is not None and r["at"] > now]
    return min(future) if future else None


def schedule_expiries(items, now: float, curve: DecayCurve) -> ExpirySchedule:
    """items 可为 DebtItem（有 created_at/expires）或 dict。"""
    rows: List[Dict[str, Any]] = []
    expired = 0
    for it in items or []:
        if isinstance(it, dict):
            iid = str(it.get("id", ""))
            created = float(it.get("created_at", 0.0))
            expires = float(it.get("expires", 0.0))
            seq = int(it.get("seq", 0))
        else:
            iid = getattr(it, "id", "")
            created = float(getattr(it, "created_at", 0.0))
            expires = float(getattr(it, "expires", 0.0))
            seq = int(getattr(it, "seq", 0))
        dec = is_expired(now, created, curve, expires)
        at = expires if expires else expiry_of(created, curve)
        rows.append({"id": iid, "at": at if at else None,
                     "expired": dec.expired, "remaining": dec.remaining
                     if dec.remaining != float("inf") else None,
                     "factor": dec.factor, "seq": seq})
        if dec.expired:
            expired += 1
    rows.sort(key=lambda r: (r["at"] is None, r["at"] or 0.0, r["seq"]))
    return ExpirySchedule(rows=rows, expires=expired,
                          next_at=next_expiry(now, rows))
