"""forecast.growth —— 增长模型：线性 / 指数拟合与预测。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


@dataclass
class GrowthModel:
    kind: str = "linear"       # linear | exponential
    slope: float = 0.0         # 线性: 每 turn 增量
    intercept: float = 0.0
    rate: float = 0.0          # 指数: 每 turn 增长率

    def predict(self, t: float) -> float:
        if self.kind == "exponential":
            return max(0.0, self.intercept * math.pow(1.0 + self.rate, t))
        return max(0.0, self.intercept + self.slope * t)


def fit_linear(xs: Sequence[float], ys: Sequence[float]) -> GrowthModel:
    n = min(len(xs), len(ys))
    if n < 2:
        y0 = float(ys[-1]) if ys else 0.0
        return GrowthModel("linear", 0.0, y0)
    mx = sum(xs[:n]) / n
    my = sum(ys[:n]) / n
    den = sum((x - mx) ** 2 for x in xs[:n])
    if den <= 1e-12:
        return GrowthModel("linear", 0.0, my)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs[:n], ys[:n])) / den
    return GrowthModel("linear", slope, my - slope * mx)


def fit_exponential(xs: Sequence[float], ys: Sequence[float]) -> GrowthModel:
    """对正数 y 做对数线性拟合：ln y = a + b x。"""
    pts = [(x, y) for x, y in zip(xs, ys) if y > 0]
    n = len(pts)
    if n < 2:
        y0 = float(ys[-1]) if ys else 0.0
        return GrowthModel("exponential", 0.0, y0, 0.0)
    xs2 = [p[0] for p in pts]
    ly = [math.log(p[1]) for p in pts]
    m = fit_linear(xs2, ly)
    rate = math.exp(m.slope) - 1.0
    intercept = math.exp(m.intercept)
    return GrowthModel("exponential", 0.0, intercept, max(0.0, rate))


def predict_growth(xs: Sequence[float], ys: Sequence[float], horizon: int,
                   *, kind: str = "linear") -> List[Tuple[int, int]]:
    m = fit_exponential(xs, ys) if kind == "exponential" else fit_linear(xs, ys)
    last = int(xs[-1]) if xs else 0
    out = []
    for h in range(1, horizon + 1):
        t = last + h
        out.append((h, int(round(m.predict(t)))))
    return out
