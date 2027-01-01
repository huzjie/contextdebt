"""decay.model —— 衰减曲线与到期判定（纯函数）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class DecayCurve:
    """一条衰减曲线的参数。kind: exponential / linear / step。"""

    kind: str = "exponential"
    half_life: float = 0.0      # exponential 用
    ttl: float = 0.0            # linear / step 用（总寿命）

    def as_dict(self) -> Dict[str, Any]:
        return {"kind": self.kind, "half_life": self.half_life, "ttl": self.ttl}


@dataclass(frozen=True)
class ExpiryDecision:
    expired: bool
    remaining: float
    factor: float


def decay_factor(age: float, curve: DecayCurve) -> float:
    """给定年龄，返回剩余权重 ∈ [0,1]。

    exponential：half_life<=0 视为不衰减（1.0）。
    linear：ttl<=0 视为不衰减；age>=ttl → 0。
    step：ttl 内为 1，之后为 0（阶梯）。
    """
    a = max(0.0, float(age))
    k = curve.kind
    if k == "exponential":
        if curve.half_life <= 0:
            return 1.0
        return round(0.5 ** (a / curve.half_life), 6)
    if k == "linear":
        if curve.ttl <= 0:
            return 1.0
        return round(max(0.0, 1.0 - a / curve.ttl), 6)
    if k == "step":
        if curve.ttl <= 0:
            return 1.0
        return 1.0 if a < curve.ttl else 0.0
    # 未知曲线按指数
    return 1.0 if curve.half_life <= 0 else round(0.5 ** (a / curve.half_life), 6)


def expiry_of(created_at: float, curve: DecayCurve) -> float:
    """理论到期时刻（0 表示永不过期）。"""
    k = curve.kind
    if k == "exponential":
        if curve.half_life <= 0:
            return 0.0
        # 指数衰减: 有效寿命取 3 个半衰期（剩余约 12.5%）
        return float(created_at) + 3.0 * curve.half_life
    if k in ("linear", "step"):
        if curve.ttl <= 0:
            return 0.0
        return float(created_at) + curve.ttl
    return float(created_at) + (3.0 * curve.half_life if curve.half_life > 0 else 0.0)


def is_expired(now: float, created_at: float, curve: DecayCurve,
               expires: float = 0.0) -> ExpiryDecision:
    eff = expires if expires else expiry_of(created_at, curve)
    if not eff:
        return ExpiryDecision(False, float("inf"), 1.0)
    remaining = eff - now
    return ExpiryDecision(now > eff, round(remaining, 6),
                          decay_factor(now - created_at, curve))
