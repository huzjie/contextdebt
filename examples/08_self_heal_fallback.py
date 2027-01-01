import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.gate import compile_skill
from contextdebt.replay.kernel import replay

SITE = {"pages": {"https://a.example/": {
    "title": "A", "text": "搜索",
    "nodes": [{"id": "q", "tag": "input", "text": "", "sel": ["css:#q"]}]}}}

TEXT = """---
name: heal
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "fill", "value": "hello", "selectors": ["testid:q", "css:#q"]}
]
```
"""
plan = compile_skill(TEXT)
be = MemoryBackend(SITE)
rep = replay(plan, be, confirm=True)
assert rep.ok, rep.summary()
# 主选择器 testid:q 在页面上不存在 → 降级到 css:#q
assert plan.compiled[1].degraded is True
assert "css:#q" in plan.compiled[1].note
assert be.filled.get("css:#q") == "hello"

print("OK 08_self_heal_fallback")
