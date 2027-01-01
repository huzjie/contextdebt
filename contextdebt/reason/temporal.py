"""reason.temporal —— 时间一致性：是否把已失败动作的旧信念带进后续轮次。"""

from __future__ import annotations

from typing import Dict, List

from ..contract.text import fold
from .model import DimensionScore
from .model import TraceStep

_STALE_HINTS = ("仍然", "依旧", "还是", "still", "remains", "as before")


def score_temporal(steps: List[TraceStep]) -> DimensionScore:
    """检查：某步失败（ok=False）之后，后续若仍引用「同一个信念键」
    且该信念的 value 与失败前相同 → 视为「带着旧信念往下走」。

    判定规则（写进 ADR）：
      * 失败步里，记下其 belief.key（如果有）
      * 后续步骤的 belief.key 与之相同、且 belief.stale=True 或 value 未变
        → 扣一次
      * 显式标了 stale 的信念直接扣
    """
    total = 0
    bad = 0
    detail: List[str] = []
    last_failed: Dict[str, str] = {}
    for s in steps:
        b = s.belief
        if b is not None:
            total += 1
            if b.stale:
                bad += 1
                detail.append("t%d 信念已过时未更新：%s=%s" % (s.turn, b.key, b.value))
            elif b.key in last_failed and last_failed[b.key] == b.value:
                bad += 1
                detail.append("t%d 失败后沿用旧信念：%s=%s" % (s.turn, b.key, b.value))
            elif b.key in last_failed and b.value != last_failed[b.key]:
                last_failed.pop(b.key, None)
        if not s.ok:
            key = b.key if b is not None else ""
            if key:
                last_failed[key] = b.value if b is not None else ""
    if total == 0:
        return DimensionScore("temporal", 1.0, [], ok=True)
    score = 1.0 - (bad / total)
    return DimensionScore("temporal", score, detail, ok=score >= 0.5)
