import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.choose.registry import Registry
from contextdebt.choose.router import score
from contextdebt.compile.gate import compile_skill

A = """---
name: alpha
version: 1.0.0
summary: 搜索
tags: [search]
---

```json
[{"action": "goto", "target": "https://a.example/"}]
```
"""
B = """---
name: beta
version: 1.0.0
summary: 搜索
tags: [search]
---

```json
[{"action": "goto", "target": "https://b.example/"}]
```
"""
reg = Registry()
reg.add(compile_skill(A))
reg.add(compile_skill(B))
h = [score(p, "搜索") for p in reg.all()]
assert h[0].score == h[1].score
assert [x.skill.name for x in reg.all()] == ["alpha", "beta"]  # 确定性顺序

print("OK 16_router_tiebreak")
