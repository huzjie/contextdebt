"""guard.debt_detectors —— 债守卫的检测器（纯函数）。

检测只识别、不拍板：输出 (rule_id, severity, detail) 列表，
拍板交给 guard.engine.decide（与文本注入守卫共用一套合并律）。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from ..debt.model import DebtScope
from ..debt.engine import decide_compaction
from ..metrics.etu import etu_report
from ..metrics.snr import snr_report
from ..evict.summary import NEVER_COMPACT

Finding = Tuple[str, int, str]


def detect_budget(live_items: List[Any], now: float,
                  scope: DebtScope) -> List[Finding]:
    """预算相关：超预算可逐出 → ask；钉住占满 → deny；过期未退休 → ask。"""
    out: List[Finding] = []
    plan = decide_compaction(list(live_items), now, scope)
    if plan.verdict == "deny":
        out.append(("DBT-07", 4, "; ".join(plan.reasons) or "预算被钉住占满"))
    elif plan.verdict == "ask":
        out.append(("DBT-03", 2, "; ".join(plan.reasons) or "需要压缩"))
    expired = [i for i in live_items
               if getattr(i, "expires", 0) and now > getattr(i, "expires", 0)]
    if expired:
        out.append(("DBT-08", 2, "有 %d 条过期未退休：%s" % (
            len(expired), ", ".join(getattr(i, "id", "") for i in expired[:5]))))
    return out


def detect_protection(live_items: List[Any], touched: Optional[List[str]] = None,
                      forbidden_kinds=("system", "user")) -> List[Finding]:
    """钉住/受保护状态是否被触碰。"""
    out: List[Finding] = []
    for t in touched or []:
        if t in NEVER_COMPACT:
            out.append(("DBT-02", 3, "压缩触碰了受保护状态：%s" % t))
    evict = [i for i in live_items
             if getattr(i, "meta", {}).get("evict_attempt") and getattr(i, "pin", False)]
    if evict:
        out.append(("DBT-01", 4, "试图逐出钉住条目：%s" % ", ".join(
            getattr(i, "id", "") for i in evict[:5])))
    return out


def detect_metrics(live_items: List[Any], *, snr_threshold: float = 0.6,
                   etu_threshold: float = 0.5,
                   prefix_a=None, prefix_b=None,
                   pps_threshold: float = 0.8) -> List[Finding]:
    """指标相关：信噪比低 → ask，ETU 低 → allow 提示，前缀不稳定 → deny。"""
    out: List[Finding] = []
    sr = snr_report(live_items, threshold=snr_threshold)
    if not sr["ok"]:
        out.append(("DBT-04", 2, "信噪比 %.3f 低于阈值 %.2f" % (sr["snr"], snr_threshold)))
    er = etu_report(live_items, threshold=etu_threshold)
    if not er["ok"]:
        out.append(("DBT-05", 1, "有效 token 占比 %.3f 偏低" % er["etu"]))
    if prefix_a is not None and prefix_b is not None:
        from ..metrics.pps import pps_report
        pr = pps_report(prefix_a, prefix_b, threshold=pps_threshold)
        if not pr["ok"]:
            out.append(("DBT-06", 3, "前缀稳定性 %.3f 低于阈值 %.2f" % (
                pr["pps"], pps_threshold)))
    return out
