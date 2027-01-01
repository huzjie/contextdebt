"""回执渲染（Markdown）。"""

from __future__ import annotations

from typing import List

from ..replay.engine import RunReport


def render(rep: RunReport) -> str:
    s = rep.summary()
    lines = [
        "# 回执：%s" % rep.skill,
        "",
        "- plan_digest: `%s`" % rep.plan_digest,
        "- ok: **%s**" % ("是" if rep.ok else "否"),
        "- 步骤: %d（成功 %d / 阻断 %d / 失败 %d）" % (
            s["steps"], s["ok_steps"], s["blocked"], s["failed"]),
        "- 耗时: %d ms" % s["elapsed_ms"],
        "",
        "| 步骤 | 动作 | 状态 | 裁决 | 说明 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rep.steps:
        lines.append("| %s | %s | %s | %s | %s |" % (
            r.sid, r.action, r.status, r.verdict,
            (r.detail or r.value or "").replace("|", "\\|")[:80]))
    return "\n".join(lines)
