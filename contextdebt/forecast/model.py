"""forecast.model —— 预测结果模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ForecastPoint:
    turn: int
    tokens: int
    level: str = "safe"

    def as_dict(self) -> Dict[str, Any]:
        return {"turn": self.turn, "tokens": self.tokens, "level": self.level}


@dataclass
class ForecastResult:
    horizon: int = 0
    budget: int = 0
    current: int = 0
    points: List[ForecastPoint] = field(default_factory=list)
    will_exceed: bool = False
    turns_to_exceed: Optional[int] = None
    risk: str = "low"
    model: str = "linear"

    def as_dict(self) -> Dict[str, Any]:
        return {
            "horizon": self.horizon, "budget": self.budget,
            "current": self.current,
            "points": [p.as_dict() for p in self.points],
            "will_exceed": self.will_exceed,
            "turns_to_exceed": self.turns_to_exceed,
            "risk": self.risk, "model": self.model,
        }
