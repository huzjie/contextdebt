"""ops.troubleshoot —— 排障：把「状态快照」变成可执行的修复建议。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DiagnoseResult:
    ok: bool = True
    issues: List[Dict[str, Any]] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "issues": self.issues,
                "suggestions": self.suggestions}


def diagnose(stats: Dict[str, Any], metrics: Optional[Dict[str, Any]] = None) -> DiagnoseResult:
    """输入 store.stats() 与可选 metrics report，给出问题与建议。"""
    out = DiagnoseResult()
    metrics = metrics or {}
    if int(stats.get("live", 0)) == 0:
        out.issues.append({"code": "EMPTY_STORE", "detail": "债表为空"})
        out.suggestions.append("先 put 几条债（DebtStore.put）再跑诊断")
    if int(stats.get("poison", 0)) > 0:
        out.issues.append({"code": "POISON_PRESENT",
                           "detail": "有 %d 条注入嫌疑条目" % stats.get("poison", 0)})
        out.suggestions.append("优先逐出 poison 条目（debt_score 已给 -10 惩罚）")
    q = (metrics.get("quality") or {})
    if float(q.get("total", 1.0)) < 0.5:
        out.issues.append({"code": "LOW_QUALITY",
                           "detail": "综合质量分 %.2f" % q.get("total", 0.0)})
        out.suggestions.append("清理低分条目或重排前缀（PPS 低时改结构不换内容）")
    if int(stats.get("pinned", 0)) > 0 and int(stats.get("tokens", 0)) > 0:
        out.suggestions.append("确认 pinned 条目是否真的需要永久占预算")
    out.ok = not out.issues
    return out
