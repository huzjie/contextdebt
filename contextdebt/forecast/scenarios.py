"""forecast.scenarios —— 情景模拟：不同政策下的预算演化对比。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..scheduler.policies import SchedulerPolicy
from .predict import forecast_budget


@dataclass
class Scenario:
    name: str
    budget: int
    history: List[int] = field(default_factory=list)
    keep_per_turn: int = 0

    def as_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "budget": self.budget,
                "history": list(self.history),
                "keep_per_turn": self.keep_per_turn}


def build_scenarios(history: List[int], budget: int) -> List[Scenario]:
    """三个情景：无压缩 / 每轮保留一半 / 每轮只保留最近 5 条。"""
    return [
        Scenario("no_compaction", budget, list(history), keep_per_turn=0),
        Scenario("half", budget, list(history), keep_per_turn=max(1, len(history) // 2)),
        Scenario("tail5", budget, list(history), keep_per_turn=min(5, len(history))),
    ]


def simulate(scenario: Scenario, horizon: int = 10) -> Dict[str, Any]:
    """简化模拟：每轮加 keep_per_turn 比例的增长。"""
    hist = list(scenario.history)
    cur = hist[-1] if hist else 0
    growth = 0.0
    if len(hist) >= 2:
        growth = max(0.0, (hist[-1] - hist[0]) / max(1, len(hist) - 1))
    if scenario.keep_per_turn:
        growth = growth * (scenario.keep_per_turn / max(1, len(hist)))
    pts = []
    v = float(cur)
    will = False
    first = None
    for h in range(1, horizon + 1):
        v += growth
        if v > scenario.budget and not will:
            will, first = True, h
        pts.append({"turn": h, "tokens": int(v),
                    "level": "over" if v > scenario.budget else "ok"})
    return {"scenario": scenario.name, "will_exceed": will,
            "turns_to_exceed": first, "points": pts}
