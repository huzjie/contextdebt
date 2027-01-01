"""reason.model —— trace 的数据模型（trace 树 / 步骤 / 主张 / 信念）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TraceEvent:
    """trace 里的一个观测事件（工具返回、页面读数等）。"""

    turn: int
    kind: str = "observe"
    text: str = ""
    ok: bool = True
    source: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"turn": self.turn, "kind": self.kind, "text": self.text,
                "ok": self.ok, "source": self.source}


@dataclass
class Belief:
    """一条任务状态信念（agent 认为「现在是什么情况」）。"""

    turn: int
    key: str
    value: str
    evidence: str = ""          # 支撑它的观测文本/出处
    stale: bool = False         # 是否已被后续失败动作证伪

    def as_dict(self) -> Dict[str, Any]:
        return {"turn": self.turn, "key": self.key, "value": self.value,
                "evidence": self.evidence, "stale": self.stale}


@dataclass
class Claim:
    """推理里的一句结论 / 主张。"""

    turn: int
    text: str
    evidence: str = ""
    grounded: Optional[bool] = None   # None=待判

    def as_dict(self) -> Dict[str, Any]:
        return {"turn": self.turn, "text": self.text,
                "evidence": self.evidence, "grounded": self.grounded}


@dataclass
class TraceStep:
    """trace 的一步：一个轮次里的推理 + 动作 + 观测。"""

    turn: int
    reasoning: str = ""
    action: str = ""
    observation: str = ""
    ok: bool = True
    claims: List[Claim] = field(default_factory=list)
    belief: Optional[Belief] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "turn": self.turn, "reasoning": self.reasoning,
            "action": self.action, "observation": self.observation,
            "ok": self.ok,
            "claims": [c.as_dict() for c in self.claims],
            "belief": self.belief.as_dict() if self.belief else None,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TraceStep":
        cl = [Claim(turn=int(c.get("turn", d.get("turn", 0))),
                    text=str(c.get("text", "")),
                    evidence=str(c.get("evidence", "")),
                    grounded=c.get("grounded")) for c in (d.get("claims") or [])]
        bd = d.get("belief")
        b = None
        if isinstance(bd, dict):
            b = Belief(turn=int(bd.get("turn", 0)), key=str(bd.get("key", "")),
                       value=str(bd.get("value", "")),
                       evidence=str(bd.get("evidence", "")),
                       stale=bool(bd.get("stale", False)))
        return cls(turn=int(d.get("turn", 0)),
                   reasoning=str(d.get("reasoning", "")),
                   action=str(d.get("action", "")),
                   observation=str(d.get("observation", "")),
                   ok=bool(d.get("ok", True)), claims=cl, belief=b)


@dataclass
class DimensionScore:
    """单个维度的得分。"""

    name: str
    score: float
    detail: List[str] = field(default_factory=list)
    ok: bool = True

    def as_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "score": round(self.score, 6),
                "ok": self.ok, "detail": list(self.detail)}
