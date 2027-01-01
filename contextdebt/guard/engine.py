"""守卫引擎：把发现映射成四值裁决。

规则：
  * severity 4/3 → deny，2 → ask，1/0 → allow
  * 规则自声明的 verdict 与 severity 映射取**更严者**（规则表可写死）
  * 所有检测器都跑完（不因命中 deny 提前退出），否则「为什么是 ask 不是 deny」无法解释
"""

from __future__ import annotations

from typing import Iterable, List, Optional

from ..contract.verdict import ALLOW, ASK, DENY, ERROR, Decision, combine, rank
from . import detectors
from .detectors import Finding
from .rules import SEVERITY_VERDICT


def _verdict_of(f: Finding) -> str:
    base = SEVERITY_VERDICT.get(f.severity, DENY)
    return base if rank(base) >= rank(f.verdict) else f.verdict


def decide(findings: Iterable[Finding]) -> Decision:
    fs = list(findings)
    if not fs:
        return Decision(ALLOW, (), "", "")
    worst = ALLOW
    reasons: List[str] = []
    rule_ids: List[str] = []
    for f in fs:
        v = _verdict_of(f)
        # 纯 allow 规则（如 ALW-01 普通 http/https 导航）不进理由：
        # 它会把「已拒绝」的解释污染成「ALW-01 普通导航；CNF-01 需确认」。
        if v == ALLOW and f.severity == 0:
            continue
        reasons.append("%s：%s" % (f.rule_id, f.detail))
        if f.rule_id not in rule_ids:
            rule_ids.append(f.rule_id)
        worst = combine(worst, v)
    return Decision(worst, tuple(reasons), ",".join(rule_ids), "")


def check_text(text: str, *, families=None) -> Decision:
    try:
        return decide(detectors.scan_text(text, families=families))
    except Exception as exc:  # 守卫自己坏了 → ERROR，不能并进 DENY
        return Decision(ERROR, ("守卫异常: %s" % exc,), "GUARD", "")


def check_step(step) -> Decision:
    try:
        return decide(detectors.scan_step(step))
    except Exception as exc:
        return Decision(ERROR, ("守卫异常: %s" % exc,), "GUARD", "")


def check_skill(skill) -> Decision:
    try:
        fs: List[Finding] = []
        for s in skill.steps:
            fs.extend(detectors.scan_step(s))
        return decide(fs)
    except Exception as exc:
        return Decision(ERROR, ("守卫异常: %s" % exc,), "GUARD", "")


def explain(decision: Decision) -> str:
    if decision.verdict == ALLOW and not decision.reasons:
        return "无规则命中（allow）"
    head = "裁决 %s（规则 %s）" % (decision.verdict, decision.rule or "-")
    return head + "；" + " / ".join(decision.reasons)
