"""metrics.snr —— 上下文信噪比。

定义（写进 ADR）：对每条条目给定一个相关性分 score ∈ [0,1]
（0=纯噪声，1=纯信号）。信噪比 = Σ(score × tokens) / Σ(tokens)。

为什么用 token 加权而不是按条数平均：上下文成本是按 token 算的；
一条 8000 token 的噪声条目比十条 20 token 的噪声条目更伤。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

from ..ranklib import mean


def _iter_rows(items: Iterable[Any]) -> List[Dict[str, Any]]:
    """兼容 dict 与对象（DebtItem / dict）。"""
    out: List[Dict[str, Any]] = []
    for it in items or []:
        if isinstance(it, dict):
            out.append(it)
        else:
            out.append({
                "id": getattr(it, "id", ""),
                "kind": getattr(it, "kind", "note"),
                "tokens": int(getattr(it, "tokens", 0)),
                "score": float(getattr(it, "score", 0.0) or 0.0),
            })
    return out


def signal_noise_ratio(items: Iterable[Any], default_score: float = 0.5) -> float:
    """返回值在 [0,1]：1=全是信号，0=全是噪声。空 → 0.0。"""
    rows = _iter_rows(items)
    if not rows:
        return 0.0
    total = 0.0
    weight = 0.0
    for r in rows:
        t = max(0, int(r.get("tokens", 0)))
        if t <= 0:
            continue
        s = float(r.get("score", default_score))
        s = max(0.0, min(1.0, s))
        total += s * t
        weight += t
    if weight <= 0:
        return 0.0
    return round(total / weight, 6)


def snr_report(items: Iterable[Any], *, threshold: float = 0.6) -> Dict[str, Any]:
    """信噪比 + 分档 + 最噪的若干条（用于给出「该清理谁」）。"""
    rows = _iter_rows(items)
    snr = signal_noise_ratio(rows)
    lowest = sorted(rows, key=lambda r: float(r.get("score", 0.0)))[:5]
    return {
        "snr": snr,
        "threshold": threshold,
        "ok": snr >= threshold,
        "items": len(rows),
        "noisy": [{"id": r.get("id"), "score": r.get("score", 0.0),
                   "tokens": r.get("tokens", 0)} for r in lowest],
        "mean_score": round(mean([float(r.get("score", 0.0)) for r in rows]), 6),
    }
