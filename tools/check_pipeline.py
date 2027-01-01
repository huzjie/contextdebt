"""管线冒烟：端到端跑一遍编译→守卫→重放→账本，并验证三个场景。"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from contextdebt.runtime.pipeline import run_pipeline  # noqa: E402

SKILL = """---
name: smoke
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "fill", "value": "hello", "selectors": ["testid:q", "css:#q"]},
  {"action": "click", "selectors": ["testid:btn"]},
  {"action": "assert", "assertion": "text", "expect": "成功", "selectors": ["testid:toast"]}
]
```
"""

SITE = {"pages": {"https://a.example/": {
    "title": "A", "text": "首页 搜索",
    "nodes": [
        {"id": "q", "tag": "input", "text": "", "sel": ["testid:q", "css:#q"]},
        {"id": "btn", "tag": "button", "text": "提交", "sel": ["testid:btn"]},
        {"id": "toast", "tag": "div", "text": "成功", "sel": ["testid:toast"]},
    ]}}}


def main() -> int:
    bad = 0
    scenarios = [
        ("happy", SKILL, SITE, True, True),
        ("no-confirm", SKILL, SITE, None, False),
        ("broken-selector", SKILL.replace('"testid:toast"', '"testid:nope"'),
         SITE, True, False),
    ]
    for name, text, site, confirm, want_ok in scenarios:
        try:
            res = run_pipeline(text, site, confirm=confirm)
        except Exception as exc:
            print("FAIL %s: 抛异常 %s" % (name, exc))
            bad += 1
            continue
        got = res.report.ok
        ledger_ok = res.ledger.verify()[0]
        if got != want_ok:
            print("FAIL %s: report.ok=%s 期望 %s" % (name, got, want_ok))
            bad += 1
        if not ledger_ok:
            print("FAIL %s: 账本链不合" % name)
            bad += 1
        if len(res.ledger.entries) == 0:
            print("FAIL %s: 账本为空" % name)
            bad += 1
    if bad:
        return 1
    print("PASS 管线冒烟 %d 场景" % len(scenarios))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
