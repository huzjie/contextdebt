"""回执卡片：一屏能看完的摘要（CLI 输出用）。"""

from __future__ import annotations

from typing import List

from ..replay.engine import RunReport


def card(rep: RunReport) -> List[str]:
    s = rep.summary()
    mark = "✅" if rep.ok else "❌"
    out = ["%s %s  %d/%d 步通过  阻断 %d  失败 %d" % (
        mark, rep.skill, s["ok_steps"], s["steps"], s["blocked"], s["failed"])]
    for r in rep.steps:
        if r.status != "ok":
            out.append("  ✗ %s %s → %s" % (r.sid, r.action, r.detail))
    return out


def text(rep: RunReport) -> str:
    return "\n".join(card(rep))
