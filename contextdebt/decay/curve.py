"""decay.curve —— 曲线注册表与按场景选曲线。"""

from __future__ import annotations

from typing import Dict

from .model import DecayCurve, decay_factor

# 预设曲线：名字 → 参数
CURVES: Dict[str, DecayCurve] = {
    "never": DecayCurve("exponential", half_life=0.0, ttl=0.0),
    "slow": DecayCurve("exponential", half_life=30.0),
    "normal": DecayCurve("exponential", half_life=10.0),
    "fast": DecayCurve("exponential", half_life=3.0),
    "linear-20": DecayCurve("linear", ttl=20.0),
    "step-15": DecayCurve("step", ttl=15.0),
}


def curve_for(name: str) -> DecayCurve:
    """按名字取曲线；未知名字抛 KeyError（别默默用默认）。"""
    if name in CURVES:
        return CURVES[name]
    raise KeyError("unknown decay curve: %s" % name)


def decay_at(age: float, curve: str | DecayCurve) -> float:
    """按名字或对象算衰减权重。"""
    c = CURVES[curve] if isinstance(curve, str) else curve
    return decay_factor(age, c)
