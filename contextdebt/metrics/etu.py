"""metrics.etu —— 有效 token 占比（Effective Token Usage）。

定义（写进 ADR）：
  每条债有三个 token 口径：
    tokens      总占用
    used        被真正引用/命中的 token（access_count > 0 且未被逐出）
    pinned      钉住的 token（system/user，永远算「有效」）
  ETU = (used + pinned) / tokens，截断到 [0,1]。

为什么不是「有多少条被访问过」：条数会被「很多没读过的小条目」稀释，
而 token 口径直接对应账单。
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..ranklib import mean


def _rows(items) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for it in items or []:
        if isinstance(it, dict):
            out.append(it)
        else:
            out.append({
                "id": getattr(it, "id", ""),
                "kind": getattr(it, "kind", "note"),
                "tokens": int(getattr(it, "tokens", 0)),
                "access_count": int(getattr(it, "access_count", 0)),
                "pin": bool(getattr(it, "pin", False)),
                "used_tokens": int(getattr(it, "used_tokens", -1)),
            })
    return out


def _used(r: Dict[str, Any]) -> int:
    if "used_tokens" in r and r.get("used_tokens") is not None and int(r.get("used_tokens", -1)) >= 0:
        return int(r["used_tokens"])
    return int(r.get("tokens", 0)) if int(r.get("access_count", 0)) > 0 else 0


def effective_token_usage(items) -> float:
    rows = _rows(items)
    total = sum(max(0, int(r.get("tokens", 0))) for r in rows)
    if total <= 0:
        return 0.0
    used = 0
    for r in rows:
        if r.get("pin"):
            used += max(0, int(r.get("tokens", 0)))
        else:
            used += max(0, min(int(r.get("tokens", 0)), _used(r)))
    return round(min(1.0, max(0.0, used / total)), 6)


def etu_report(items, *, threshold: float = 0.5) -> Dict[str, Any]:
    rows = _rows(items)
    etu = effective_token_usage(rows)
    dead = [r for r in rows
            if not r.get("pin") and int(r.get("access_count", 0)) <= 0]
    dead_tokens = sum(int(r.get("tokens", 0)) for r in dead)
    return {
        "etu": etu,
        "threshold": threshold,
        "ok": etu >= threshold,
        "items": len(rows),
        "dead_items": len(dead),
        "dead_tokens": dead_tokens,
        "dead_ids": [r.get("id") for r in dead[:10]],
        "mean_access": round(mean([int(r.get("access_count", 0)) for r in rows]), 4),
    }
