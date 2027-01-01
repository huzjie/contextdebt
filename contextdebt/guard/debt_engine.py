"""guard.debt_engine —— 债守卫的引擎入口（检测 → 合并 → 四值裁决）。"""

from __future__ import annotations

from typing import Any, List, Optional

from ..contract.verdict import ALLOW, ERROR, Decision
from ..debt.model import DebtScope
from .debt_detectors import detect_budget, detect_metrics, detect_protection
from .debt_rules import decide_debt


def check_debt(live_items: List[Any], now: float, *,
               scope: Optional[DebtScope] = None,
               touched: Optional[List[str]] = None,
               prefix_a=None, prefix_b=None,
               snr_threshold: float = 0.6,
               etu_threshold: float = 0.5,
               pps_threshold: float = 0.8) -> Decision:
    """对当前上下文「债表」做一次完整裁决。"""
    try:
        sc = scope or DebtScope()
        fs = []
        fs.extend(detect_budget(live_items, now, sc))
        fs.extend(detect_protection(live_items, touched))
        fs.extend(detect_metrics(live_items, snr_threshold=snr_threshold,
                                 etu_threshold=etu_threshold,
                                 prefix_a=prefix_a, prefix_b=prefix_b,
                                 pps_threshold=pps_threshold))
        return decide_debt(fs)
    except Exception as exc:  # 守卫坏了 → ERROR，不能并进 DENY
        return Decision(ERROR, ("债守卫异常: %s" % exc,), "GUARD", "")
