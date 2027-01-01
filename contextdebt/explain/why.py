"""解释层：把裁决变成人能看懂的一句理由。

规则：每条理由都要带规则 id；不能只说「被拒绝」。
"""

from __future__ import annotations

from typing import Dict, List

from ..contract.verdict import Decision


def why(decision: Decision) -> str:
    if decision.verdict == "allow":
        if not decision.reasons:
            return "放行：没有命中任何守卫规则"
        return "放行：" + "；".join(decision.reasons)
    tag = {"ask": "需确认", "deny": "已拒绝", "error": "守卫异常"}.get(
        decision.verdict, decision.verdict)
    body = "；".join(decision.reasons) or decision.rule or "无理由"
    return "%s：%s" % (tag, body)


def timeline(decisions: List[Decision]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for d in decisions:
        out.append({"verdict": d.verdict, "text": why(d)})
    return out


def summarize(decisions: List[Decision]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for d in decisions:
        out[d.verdict] = out.get(d.verdict, 0) + 1
    return out
