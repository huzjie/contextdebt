"""forecast.predict —— 预算预测与风险分级。"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from .growth import fit_exponential, fit_linear
from .model import ForecastPoint, ForecastResult


def risk_level(will_exceed: bool, turns_to_exceed: Optional[int],
               horizon: int) -> str:
    if not will_exceed:
        return "low"
    if turns_to_exceed is None:
        return "low"
    if turns_to_exceed <= max(1, horizon // 4):
        return "high"
    if turns_to_exceed <= max(1, horizon // 2):
        return "medium"
    return "low"


def forecast_budget(history: Sequence[int], budget: int, *,
                    horizon: int = 10, kind: str = "linear") -> ForecastResult:
    """用历史每轮 token 序列预测接下来 horizon 轮是否超预算。"""
    hist = [int(h) for h in history or []]
    cur = hist[-1] if hist else 0
    xs = list(range(len(hist)))
    m = fit_exponential(xs, hist) if kind == "exponential" else fit_linear(xs, hist)
    points: List[ForecastPoint] = []
    will = False
    first_turn: Optional[int] = None
    for h in range(1, horizon + 1):
        t = len(hist) - 1 + h
        val = int(round(m.predict(t)))
        over = val > budget
        if over and not will:
            will = True
            first_turn = h
        points.append(ForecastPoint(turn=h, tokens=val,
                                    level="over" if over else "ok"))
    risk = risk_level(will, first_turn, horizon)
    return ForecastResult(horizon=horizon, budget=budget, current=cur,
                          points=points, will_exceed=will,
                          turns_to_exceed=first_turn, risk=risk, model=kind)
