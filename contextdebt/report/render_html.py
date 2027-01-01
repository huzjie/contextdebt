"""回执渲染（HTML，全部字段转义）。"""

from __future__ import annotations

import html as _html

from ..replay.engine import RunReport

_HEAD = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>contextdebt 回执</title>
<style>
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;margin:24px;color:#1d2129}
table{border-collapse:collapse;width:100%%;font-size:13px}
th,td{border:1px solid #e5e6eb;padding:6px 8px;text-align:left}
th{background:#f2f3f5}
.ok{color:#006622}.bad{color:#b30000}.ask{color:#b35c00}
</style></head><body>"""


def render(rep: RunReport) -> str:
    rows = []
    for r in rep.steps:
        cls = "ok" if r.status == "ok" else ("bad" if r.status == "failed" else "ask")
        rows.append(
            "<tr><td>%s</td><td>%s</td><td class=\"%s\">%s</td><td>%s</td><td>%s</td></tr>" % (
                _html.escape(r.sid), _html.escape(r.action), cls,
                _html.escape(r.status), _html.escape(r.verdict),
                _html.escape(r.detail or r.value)))
    body = (
        "<h1>回执：%s</h1><p>plan_digest: <code>%s</code> · %s</p>"
        "<table><thead><tr><th>步骤</th><th>动作</th><th>状态</th>"
        "<th>裁决</th><th>说明</th></tr></thead><tbody>%s</tbody></table>"
        % (_html.escape(rep.skill), _html.escape(rep.plan_digest),
           "通过" if rep.ok else "未通过", "".join(rows)))
    return _HEAD + body + "</body></html>"
