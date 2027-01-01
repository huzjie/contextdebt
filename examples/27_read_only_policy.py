import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.gate import compile_skill
from contextdebt.guard.policy import load as load_policy
from contextdebt.replay.kernel import replay

TEXT = """---
name: write-demo
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "click", "selectors": ["testid:btn"]}
]
```
"""
plan = compile_skill(TEXT)
site = {"pages": {"https://a.example/": {
    "title": "A", "text": "",
    "nodes": [{"id": "btn", "tag": "button", "text": "b", "sel": ["testid:btn"]}]}}}
pol = load_policy({"allow_hosts": ["a.example"],
                   "block_actions": ["click"],
                   "confirm_actions": ["click"]})
rep = replay(plan, MemoryBackend(site), policy=pol, confirm=True)
assert not rep.ok
assert rep.steps[1].status == "blocked"
assert rep.steps[1].verdict == "deny"

print("OK 27_read_only_policy")
