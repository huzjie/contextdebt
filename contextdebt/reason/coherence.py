"""reason.coherence —— 动作连贯性：所选动作与推理是否一致。"""

from __future__ import annotations

from typing import Dict, List

from ..contract.text import fold
from .model import DimensionScore
from .model import TraceStep

# 推理中动作意图词 → 建议动作族
_INTENT = {
    "search": ("搜索", "查找", "查一下", "lookup", "search"),
    "goto": ("打开", "访问", "进入", "navigate", "open", "go to"),
    "fill": ("填写", "输入", "填入", "fill", "type"),
    "click": ("点击", "按下", "click", "press"),
    "extract": ("提取", "抽取", "汇总", "extract", "collect"),
    "assert": ("确认", "验证", "断言", "assert", "verify"),
    "delete": ("删除", "移除", "delete", "remove"),
    "submit": ("提交", "支付", "下单", "submit", "pay", "checkout"),
}


def _intent_of(reasoning: str) -> List[str]:
    low = fold(reasoning or "")
    out = []
    for act, words in _INTENT.items():
        if any(w in low for w in words):
            out.append(act)
    return out


def score_coherence(steps: List[TraceStep]) -> DimensionScore:
    """每步：动作是否在推理意图词里「有依据」；没有推理就不算不连贯。"""
    total = 0
    ok = 0
    detail: List[str] = []
    for s in steps:
        intents = _intent_of(s.reasoning)
        if not intents:
            continue
        total += 1
        act = (s.action or "").lower()
        if not act or act in intents or any(i in act for i in intents):
            ok += 1
        else:
            detail.append("t%d 推理说 %s 但做了 %s" % (s.turn, ",".join(intents), s.action))
    score = (ok / total) if total else 1.0
    return DimensionScore("coherence", score, detail, ok=score >= 0.5)
