"""计划预览：编译期就能看到「要做什么」，不用等真跑。"""

from __future__ import annotations

from typing import Any, Dict, List

from ..compile.gate import Plan
from ..selectors.chain import describe, fallback_key


def _row(cstep) -> Dict[str, Any]:
    s = cstep.step
    return {
        "sid": s.sid,
        "action": s.action,
        "detail": cstep.note,
        "chain": describe(cstep.chain) if cstep.chain else "-",
        "value": s.value,
        "blocked": bool(s.destructive),
    }


def preview(plan: Plan) -> Dict[str, Any]:
    rows = [_row(c) for c in plan.compiled]
    return {
        "skill": plan.skill.name,
        "steps": rows,
        "digest": plan.digest,
        "warnings": list(plan.warnings),
    }


def render_text(plan: Plan) -> str:
    p = preview(plan)
    lines = ["技能 %s（%d 步，digest %s）" % (
        p["skill"], len(p["steps"]), p["digest"][:12])]
    for r in p["steps"]:
        lines.append("  %s %-9s %s" % (r["sid"], r["action"], r["chain"]))
    for w in p["warnings"]:
        lines.append("  ! %s" % w)
    return "\n".join(lines)


def render_html(plan: Plan) -> str:
    """HTML 预览（必须转义）。"""
    import html as _html
    p = preview(plan)
    rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            _html.escape(r["sid"]), _html.escape(r["action"]),
            _html.escape(r["chain"]))
        for r in p["steps"])
    return ("<table><thead><tr><th>步骤</th><th>动作</th><th>选择器链</th></tr>"
            "</thead><tbody>%s</tbody></table>" % rows)
