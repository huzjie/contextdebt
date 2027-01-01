"""回执比对：两次重放是否一致（用于基线回归）。"""

from __future__ import annotations

from typing import Any, Dict, List

from .engine import RunReport


def compare(a: RunReport, b: RunReport) -> Dict[str, Any]:
    """比较两次回执。只比「可复现字段」，不比耗时。"""
    diffs: List[Dict[str, Any]] = []
    sa = {(s.sid, s.action): s for s in a.steps}
    sb = {(s.sid, s.action): s for s in b.steps}
    for key in sorted(set(sa) | set(sb)):
        x = sa.get(key)
        y = sb.get(key)
        if x is None or y is None:
            diffs.append({"sid": key[0], "why": "步骤只在其中一次出现"})
            continue
        if x.status != y.status:
            diffs.append({"sid": key[0], "why": "status", "a": x.status, "b": y.status})
        if x.value != y.value:
            diffs.append({"sid": key[0], "why": "value", "a": x.value, "b": y.value})
        if x.selector_used != y.selector_used:
            diffs.append({"sid": key[0], "why": "selector", "a": x.selector_used,
                          "b": y.selector_used})
    return {
        "same": not diffs,
        "diffs": diffs,
        "a": a.summary(),
        "b": b.summary(),
    }


def same_fingerprint(a: RunReport, b: RunReport) -> bool:
    from .kernel import digest_report
    return digest_report(a) == digest_report(b)
