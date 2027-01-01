import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.compile.gate import compile_skill

TEXT = """---
name: chain-demo
version: 1.0.0
---

```json
[
  {"action": "click", "selectors": ["css:#submit", "testid:submit", "label:提交"]},
  {"action": "fill", "value": "x", "selectors": ["text:搜索", "css:#q"]}
]
```
"""
plan = compile_skill(TEXT)
c0 = plan.compiled[0]
assert [s.kind for s in c0.chain] == ["testid", "label", "css"], [s.kind for s in c0.chain]
assert c0.chain[0].priority > c0.chain[-1].priority
c1 = plan.compiled[1]
assert c1.chain[0].kind == "css"

print("OK 07_selector_chain")
