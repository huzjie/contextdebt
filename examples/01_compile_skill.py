import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.compile.gate import compile_skill

TEXT = """---
name: demo
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://shop.example.com/"},
  {"action": "click", "selectors": ["testid:hero-title", "css:h1"]}
]
```
"""

plan = compile_skill(TEXT)
assert plan.skill.name == "demo"
assert plan.skill.step_count == 2
assert len(plan.compiled[1].chain) == 2
print("OK 编译", plan.skill.name, plan.skill.step_count, "步")
