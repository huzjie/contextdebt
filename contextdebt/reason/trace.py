"""reason.trace —— trace 的解析 / 构造 / 从账本与日志恢复。"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

from .model import TraceStep


def parse_trace(data: Iterable[Any]) -> List[TraceStep]:
    """把 dict 列表 / 已有 TraceStep / 带 as_dict 的对象统一成 TraceStep 列表。"""
    out: List[TraceStep] = []
    for i, d in enumerate(data or []):
        if isinstance(d, TraceStep):
            out.append(d)
            continue
        if hasattr(d, "as_dict"):
            d = d.as_dict()
        if not isinstance(d, dict):
            continue
        if "turn" not in d:
            d = dict(d)
            d["turn"] = i
        out.append(TraceStep.from_dict(d))
    return out


def steps_from_ledger(entries: Iterable[Any]) -> List[TraceStep]:
    """从哈希链账本条目恢复一份最小 trace（subject 当推理、verdict 当结果）。"""
    out: List[TraceStep] = []
    for i, e in enumerate(entries or []):
        if hasattr(e, "as_dict"):
            d = e.as_dict()
        else:
            d = dict(e)
        out.append(TraceStep(
            turn=i,
            reasoning=str(d.get("subject", "")),
            action=str((d.get("extra") or {}).get("action", "")),
            observation="",
            ok=str(d.get("verdict", "")) in ("allow", "", "ok"),
        ))
    return out
