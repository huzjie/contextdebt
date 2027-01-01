"""decay.timeline —— 上下文时间线（把账本/事件排成可读的审计序列）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from ..contract.canonical import digest as _digest


@dataclass
class TimelineEvent:
    at: float
    kind: str
    subject: str
    detail: str = ""
    verdict: str = ""
    tokens: int = 0
    meta: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {"at": self.at, "kind": self.kind, "subject": self.subject,
                "detail": self.detail, "verdict": self.verdict,
                "tokens": self.tokens, "meta": dict(self.meta)}


@dataclass
class Timeline:
    events: List[TimelineEvent] = field(default_factory=list)
    started: Optional[float] = None
    ended: Optional[float] = None

    @property
    def duration(self) -> float:
        if self.started is None or self.ended is None:
            return 0.0
        return max(0.0, self.ended - self.started)

    @property
    def span(self) -> float:
        return self.duration

    def tokens(self) -> int:
        return sum(e.tokens for e in self.events)

    def digest(self) -> str:
        return _digest([e.as_dict() for e in self.events])

    def as_dict(self) -> Dict[str, Any]:
        return {"started": self.started, "ended": self.ended,
                "duration": self.duration, "tokens": self.tokens(),
                "digest": self.digest(),
                "events": [e.as_dict() for e in self.events]}


def build_timeline(events: Iterable[Any], *, sort: bool = True) -> Timeline:
    """输入：TimelineEvent / dict / 账本 Entry / 带 as_dict 的对象。"""
    out: List[TimelineEvent] = []
    for e in events or []:
        if isinstance(e, TimelineEvent):
            out.append(e)
            continue
        if hasattr(e, "as_dict"):
            d = e.as_dict()
        elif isinstance(e, dict):
            d = e
        else:
            continue
        out.append(TimelineEvent(
            at=float(d.get("at", d.get("ts", 0.0))),
            kind=str(d.get("kind", "event")),
            subject=str(d.get("subject", "")),
            detail=str(d.get("detail", "")),
            verdict=str(d.get("verdict", "")),
            tokens=int(d.get("tokens", 0)),
            meta=dict(d.get("meta") or {}),
        ))
    if sort:
        out.sort(key=lambda x: (x.at, x.kind, x.subject))
    started = out[0].at if out else None
    ended = out[-1].at if out else None
    return Timeline(events=out, started=started, ended=ended)
