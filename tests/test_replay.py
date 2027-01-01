import unittest

from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.gate import compile_skill
from contextdebt.contract.verdict import ALLOW, ASK, DENY
from contextdebt.guard.policy import Policy
from contextdebt.ledger import Ledger
from contextdebt.replay.compare import compare, same_fingerprint
from contextdebt.replay.engine import Engine
from contextdebt.replay.kernel import digest_report, replay

SITE = {
    "pages": {
        "https://a.example/": {
            "title": "A", "text": "首页",
            "nodes": [
                {"id": "q", "tag": "input", "text": "", "sel": ["testid:q", "css:#q"]},
                {"id": "btn", "tag": "button", "text": "提交", "sel": ["testid:btn"]},
                {"id": "toast", "tag": "div", "text": "成功", "sel": ["testid:toast"]},
            ],
        }
    }
}

SKILL = """---
name: demo
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "fill", "value": "x", "selectors": ["testid:q", "css:#q"]},
  {"action": "click", "selectors": ["testid:btn"]},
  {"action": "assert", "assertion": "text", "expect": "成功", "selectors": ["testid:toast"]}
]
```
"""

SIMPLE = """---
name: simple
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "assert", "assertion": "text", "expect": "首页", "selectors": ["testid:toast"]}
]
```
"""


class TestEngine(unittest.TestCase):
    def test_run_ok(self):
        plan = compile_skill(SKILL)
        rep = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertTrue(rep.ok, rep.summary())
        self.assertEqual(len(rep.steps), 4)

    def test_run_ask_blocked_without_confirm(self):
        plan = compile_skill(SKILL)
        rep = replay(plan, MemoryBackend(SITE), confirm=None)
        self.assertFalse(rep.ok)
        self.assertEqual(rep.steps[2].status, "blocked")
        self.assertEqual(rep.steps[2].verdict, ASK)

    def test_confirm_true_downgrades_ask(self):
        plan = compile_skill(SKILL)
        rep = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertEqual(rep.steps[2].verdict, ALLOW)

    def test_deny_not_bypassed_by_confirm(self):
        t = SIMPLE.replace("https://a.example/", "javascript:alert(1)")
        plan = compile_skill(t)
        rep = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertEqual(rep.steps[0].verdict, DENY)
        self.assertEqual(rep.steps[0].status, "blocked")

    def test_policy_block_action(self):
        plan = compile_skill(SKILL)
        pol = Policy(block_actions=("click",))
        rep = replay(plan, MemoryBackend(SITE), policy=pol, confirm=True)
        self.assertFalse(rep.ok)
        self.assertEqual(rep.steps[2].verdict, DENY)

    def test_ledger_entries_per_step(self):
        plan = compile_skill(SKILL)
        led = Ledger()
        rep = replay(plan, MemoryBackend(SITE), ledger=led, confirm=True)
        self.assertEqual(len(led.entries), len(rep.steps))
        self.assertTrue(led.verify()[0])

    def test_failed_step_writes_ledger(self):
        plan = compile_skill(SIMPLE.replace('"testid:toast"', '"testid:missing"'))
        led = Ledger()
        rep = replay(plan, MemoryBackend(SITE), ledger=led, confirm=True)
        self.assertFalse(rep.ok)
        self.assertEqual(rep.steps[1].status, "failed")
        self.assertEqual(len(led.entries), 2)

    def test_deterministic(self):
        plan = compile_skill(SKILL)
        a = replay(plan, MemoryBackend(SITE), confirm=True)
        b = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertEqual(digest_report(a), digest_report(b))

    def test_replay_does_not_stop_on_failure(self):
        t = """---
name: x
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "click", "selectors": ["testid:missing"]},
  {"action": "assert", "assertion": "text", "expect": "首页", "selectors": ["testid:toast"]}
]
```
"""
        plan = compile_skill(t)
        rep = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertEqual(len(rep.steps), 2)

    def test_self_heal_uses_css(self):
        t = """---
name: x
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "fill", "value": "v", "selectors": ["testid:nope", "css:#q"]}
]
```
"""
        plan = compile_skill(t)
        be = MemoryBackend(SITE)
        rep = replay(plan, be, confirm=True)
        self.assertTrue(rep.ok, rep.summary())
        self.assertEqual(be.filled.get("css:#q"), "v")
        self.assertTrue(plan.compiled[1].degraded)

    def test_unsupported_action_in_engine(self):
        # 动作在编译期已白名单，这里验证 assert 类型齐全
        for kind, expect in [("exists", ""), ("text", "成功"), ("url", "/")]:
            t = """---
name: x
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a.example/"},
  {"action": "assert", "assertion": "%s", "expect": "%s", "selectors": ["testid:toast"]}
]
```
""" % (kind, expect)
            plan = compile_skill(t)
            rep = replay(plan, MemoryBackend(SITE), confirm=True)
            self.assertTrue(rep.ok, (kind, rep.summary()))

    def test_run_report_serialization(self):
        plan = compile_skill(SKILL)
        rep = replay(plan, MemoryBackend(SITE), confirm=True)
        d = rep.as_dict()
        self.assertIn("steps", d)
        self.assertEqual(d["ok"], True)

    def test_engine_class(self):
        plan = compile_skill(SKILL)
        eng = Engine(MemoryBackend(SITE), Policy())
        rep = eng.run(plan, confirm=True)
        self.assertTrue(rep.ok)


class TestCompare(unittest.TestCase):
    def test_same(self):
        plan = compile_skill(SKILL)
        a = replay(plan, MemoryBackend(SITE), confirm=True)
        b = replay(plan, MemoryBackend(SITE), confirm=True)
        self.assertTrue(compare(a, b)["same"])
        self.assertTrue(same_fingerprint(a, b))

    def test_diff_value(self):
        plan = compile_skill(SKILL)
        site2 = {k: v for k, v in SITE.items()}
        site2 = {"pages": {"https://a.example/": {
            "title": "A", "text": "首页",
            "nodes": [
                {"id": "q", "tag": "input", "text": "", "sel": ["testid:q", "css:#q"]},
                {"id": "btn", "tag": "button", "text": "提交", "sel": ["testid:btn"]},
                {"id": "toast", "tag": "div", "text": "失败", "sel": ["testid:toast"]},
            ]}}}
        a = replay(plan, MemoryBackend(SITE), confirm=True)
        b = replay(plan, MemoryBackend(site2), confirm=True)
        c = compare(a, b)
        self.assertFalse(c["same"])
        self.assertTrue(any(d["why"] == "status" for d in c["diffs"]))

    def test_diff_missing_step(self):
        plan = compile_skill(SKILL)
        a = replay(plan, MemoryBackend(SITE), confirm=True)
        b = replay(compile_skill(SIMPLE), MemoryBackend(SITE), confirm=True)
        c = compare(a, b)
        self.assertFalse(c["same"])


if __name__ == "__main__":
    unittest.main()
