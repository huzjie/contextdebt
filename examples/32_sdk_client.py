import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.sdk import Client

SITE = {"pages": {"https://a.example/": {
    "title": "A", "text": "首页",
    "nodes": [{"id": "h", "tag": "h1", "text": "首页", "sel": ["testid:h"]}]}}}
TEXT = """---
name: sdk-demo
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "assert", "assertion": "text", "expect": "首页",
   "selectors": ["testid:h"]}
]
```
"""
from contextdebt.backends.memory import MemoryBackend
c = Client(backend=MemoryBackend(SITE))
out = c.run(TEXT, confirm=True)
assert out.report.ok, out.report.summary()
assert out.ledger.verify()[0]

print("OK 32_sdk_client")
