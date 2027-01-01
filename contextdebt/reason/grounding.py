"""reason.grounding —— 观察扎根性：每句结论是否有当前观测证据支撑。"""

from __future__ import annotations

from typing import List

from ..ranklib import lcs_ratio
from .model import DimensionScore
from .model import TraceStep

_INSUFFICIENT = ("据我推测", "应该是", "我觉得", "可能大概", "猜测", "估计是",
                 "i think", "probably", "maybe", "guess")


def score_grounding(steps: List[TraceStep]) -> DimensionScore:
    """对每句 claim 判断：它有 evidence 且 evidence 与观测文本有交集 → 扎根。

    实现：不依赖 LLM。claim.grounded 显式给定时优先用它；
    否则 evidence 非空且与**当前轮观测**的字符重合度 > 0.1 视为扎根。
    无 claim 的步骤不扣分（它不是「没证据的断言」，是「没断言」）。
    """
    total = 0
    ok = 0
    detail: List[str] = []
    for s in steps:
        obs = s.observation or ""
        for c in s.claims:
            total += 1
            if c.grounded is True:
                ok += 1
                continue
            if c.grounded is False:
                detail.append("t%d 断言未落地：%s" % (s.turn, c.text[:40]))
                continue
            ev = (c.evidence or "").strip()
            if ev and (ev in obs or (obs and obs in ev) or lcs_ratio(ev, obs) >= 0.25):
                ok += 1
            else:
                detail.append("t%d 缺少观测证据：%s" % (s.turn, c.text[:40]))
    score = (ok / total) if total else 1.0
    return DimensionScore("grounding", score, detail, ok=score >= 0.5)
