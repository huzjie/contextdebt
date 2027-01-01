"""guard.debt_rules —— 上下文债的四值守卫规则映射（rule → verdict）。

守卫引擎的规则表是数据；这里把「债」相关的检测发现映射成统一四值裁决。
与 guard/rules.py 的 SEVERITY_VERDICT 同语义：severity 4/3→deny，2→ask，
1/0→allow。不认识的 severity 默认 deny（宁可严）。
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from ..contract.verdict import ALLOW, ASK, DENY, ERROR, Decision, combine
from .rules import SEVERITY_VERDICT


def verdict_for(severity: int, declared: Optional[str] = None) -> str:
    base = SEVERITY_VERDICT.get(int(severity), DENY)
    if declared:
        from ..contract.verdict import rank
        return declared if rank(declared) >= rank(base) else base
    return base


def decide_debt(findings: Iterable[Tuple[str, int, str]],
                declared: Optional[str] = None) -> Decision:
    """findings: [(rule_id, severity, detail)] → Decision。"""
    fs = list(findings or [])
    if not fs:
        return Decision(ALLOW, (), "", "")
    worst = ALLOW
    reasons: List[str] = []
    rules: List[str] = []
    for rid, sev, detail in fs:
        v = verdict_for(sev, declared)
        if v == ALLOW and int(sev) == 0:
            continue
        reasons.append("%s：%s" % (rid, detail))
        if rid not in rules:
            rules.append(rid)
        worst = combine(worst, v)
    return Decision(worst, tuple(reasons), ",".join(rules), "")


# 债守卫的规则表（数据）
DEBT_RULES = {
    "DBT-01": (4, "钉住条目（system/user）被压缩 → 禁止"),
    "DBT-02": (3, "压缩触碰了 never_compact 状态 → 禁止"),
    "DBT-03": (2, "超出预算但可逐出 → 需要压缩确认"),
    "DBT-04": (2, "信噪比低于阈值 → 建议清理噪声"),
    "DBT-05": (1, "有效 token 占比偏低 → 提示"),
    "DBT-06": (3, "前缀稳定性低于阈值 → 缓存失效风险"),
    "DBT-07": (4, "预算被钉住条目占满，无法逐出 → 拒绝"),
    "DBT-08": (2, "过期条目未退休 → 需要处理"),
}
