"""report.debt_render —— 上下文债回执渲染（md / json，字段全转义）。

与 guard 回执同一套原则：HTML 入口全部 html.escape，字段顺序稳定
（json 用 sort_keys，md 用固定小节），保证同一数据两次渲染字节一致。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from ..debt.model import DebtReport


def _row(name: str, value: Any) -> str:
    return "| %s | %s |" % (name, value)


def render_debt_md(report: DebtReport) -> str:
    d = report.as_dict()
    lines: List[str] = []
    lines.append("# 上下文债回执")
    lines.append("")
    lines.append("- 债域：`%s`" % d["scope"])
    lines.append("- 裁决：**%s**" % d["verdict"])
    lines.append("- 压缩前 token：%d → 压缩后：%d（回收 %d）" % (
        d["tokens_before"], d["tokens_after"], d["reclaimed"]))
    lines.append("")
    lines.append("## 逐条得分")
    lines.append("")
    lines.append("| 条目 | 得分 |")
    lines.append("|---|---|")
    for iid, sc in sorted(d["scores"].items()):
        lines.append(_row(iid, "%.3f" % sc))
    lines.append("")
    lines.append("## 保留 / 逐出")
    lines.append("")
    lines.append("- 保留（%d）：%s" % (len(d["kept_ids"]), ", ".join(d["kept_ids"]) or "-"))
    lines.append("- 逐出（%d）：%s" % (len(d["evicted_ids"]), ", ".join(d["evicted_ids"]) or "-"))
    lines.append("")
    if d["reasons"]:
        lines.append("## 理由")
        lines.append("")
        for r in d["reasons"]:
            lines.append("- %s" % r)
    return "\n".join(lines)


def render_debt_json(report: DebtReport) -> str:
    return json.dumps(report.as_dict(), ensure_ascii=False, sort_keys=True, indent=2)
