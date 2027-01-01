"""reason.grader —— 三维度打分与综合报告。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .coherence import score_coherence
from .grounding import score_grounding
from .model import DimensionScore, TraceStep
from .temporal import score_temporal

# 维度权重（合计 1.0）
WEIGHTS = {"grounding": 0.40, "coherence": 0.30, "temporal": 0.30}


@dataclass
class ReasoningReport:
    steps: int = 0
    grounding: DimensionScore = field(default_factory=lambda: DimensionScore("grounding", 0.0))
    coherence: DimensionScore = field(default_factory=lambda: DimensionScore("coherence", 0.0))
    temporal: DimensionScore = field(default_factory=lambda: DimensionScore("temporal", 0.0))
    total: float = 0.0
    grade: str = "C"
    labels: List[str] = field(default_factory=list)
    per_turn: List[Dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "steps": self.steps,
            "grounding": self.grounding.as_dict(),
            "coherence": self.coherence.as_dict(),
            "temporal": self.temporal.as_dict(),
            "total": round(self.total, 6),
            "grade": self.grade,
            "labels": list(self.labels),
            "per_turn": list(self.per_turn),
        }


def grade_of(total: float) -> str:
    if total >= 0.85:
        return "A"
    if total >= 0.7:
        return "B"
    if total >= 0.5:
        return "C"
    return "D"


def grade_trace(steps: List[TraceStep], *,
                threshold: float = 0.7,
                weights: Optional[Dict[str, float]] = None) -> ReasoningReport:
    """对一条 trace 做三维审计。steps 为空 → 不得分（grade D）。"""
    steps = list(steps or [])
    if not steps:
        return ReasoningReport(steps=0, grade="D",
                               labels=["empty_trace"])
    g = score_grounding(steps)
    c = score_coherence(steps)
    t = score_temporal(steps)
    w = dict(WEIGHTS)
    if weights:
        w.update(weights)
    total = (g.score * w.get("grounding", 0.40)
             + c.score * w.get("coherence", 0.30)
             + t.score * w.get("temporal", 0.30))
    labels: List[str] = []
    if g.score < 0.5:
        labels.append("weak_grounding")
    if c.score < 0.5:
        labels.append("incoherent_actions")
    if t.score < 0.5:
        labels.append("stale_belief")
    if total < threshold:
        labels.append("low_reliability")
    rep = ReasoningReport(
        steps=len(steps), grounding=g, coherence=c, temporal=t,
        total=total, grade=grade_of(total), labels=labels,
        per_turn=[{"turn": s.turn, "action": s.action, "ok": s.ok} for s in steps],
    )
    return rep
