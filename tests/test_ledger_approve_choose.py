import os
import tempfile
import unittest

from contextdebt.approve.gate import ApprovalGate
from contextdebt.approve.queue import ApprovalQueue, request_id
from contextdebt.choose.registry import Registry
from contextdebt.choose.router import route, score
from contextdebt.compile.gate import compile_skill
from contextdebt.contract.verdict import ALLOW, ASK, DENY, Decision
from contextdebt.ledger import GENESIS, Ledger, by_kind, by_verdict, load_entries, sum_tokens
from contextdebt.ledger.ledger import compute_hash


class TestLedger(unittest.TestCase):
    def test_chain(self):
        led = Ledger()
        led.extend("a", "x")
        led.extend("b", "y")
        ok, problems = led.verify()
        self.assertTrue(ok, problems)
        self.assertEqual(led.entries[0].prev_hash, GENESIS)
        self.assertEqual(led.entries[1].prev_hash, led.entries[0].entry_hash)

    def test_tamper_field(self):
        led = Ledger()
        led.extend("a", "x")
        e = led.entries[0]
        object.__setattr__(e, "verdict", "deny")
        ok, problems = led.verify()
        self.assertFalse(ok)

    def test_tamper_prev(self):
        led = Ledger()
        led.extend("a", "x")
        led.extend("b", "y")
        object.__setattr__(led.entries[1], "prev_hash", "f" * 64)
        ok, problems = led.verify()
        self.assertFalse(ok)

    def test_delete_middle_breaks_chain(self):
        led = Ledger()
        led.extend("a", "x")
        led.extend("b", "y")
        led.extend("c", "z")
        del led.entries[1]
        ok, problems = led.verify()
        self.assertFalse(ok)

    def test_anchor_only_breaks_first(self):
        # 改首条只断锚点（GENESIS 是外置常量）——这是哈希链的固有限制，
        # 写进 ADR 而不是假装不存在。
        led = Ledger()
        led.extend("a", "x")
        led.extend("b", "y")
        ok, _ = led.verify()
        self.assertTrue(ok)
        led.entries[0] = led.entries[0].__class__(
            **{**led.entries[0].__dict__,
               "prev_hash": "1" * 64,
               "entry_hash": compute_hash(0, led.entries[0].ts, "a", "x", "", "allow",
                                          0, "1" * 64)})
        ok2, problems2 = led.verify()
        self.assertFalse(ok2)
        self.assertTrue(any("锚点" in p["why"] for p in problems2))

    def test_persist_and_load(self):
        tmp = os.path.join(tempfile.mkdtemp(), "l.jsonl")
        led = Ledger(tmp)
        led.extend("a", "x")
        led.extend("b", "y")
        led2 = Ledger(tmp)
        self.assertEqual(len(led2.entries), 2)
        self.assertTrue(led2.verify()[0])

    def test_load_entries_missing(self):
        self.assertEqual(load_entries("/nope/nope.jsonl"), [])

    def test_chain_status(self):
        led = Ledger()
        led.extend("a", "x")
        s = led.chain_status()
        self.assertEqual(s["count"], 1)
        self.assertTrue(s["ok"])

    def test_sum_and_group(self):
        led = Ledger()
        led.extend("a", "x", tokens=10)
        led.extend("b", "y", tokens=5, verdict="deny")
        self.assertEqual(sum_tokens(led.entries), 15)
        self.assertEqual(by_kind(led.entries), {"a": 1, "b": 1})
        self.assertEqual(by_verdict(led.entries), {"allow": 1, "deny": 1})

    def test_bad_jsonl(self):
        from contextdebt.contract.errors import LoomError
        tmp = os.path.join(tempfile.mkdtemp(), "bad.jsonl")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("not json\n")
        with self.assertRaises(LoomError):
            load_entries(tmp)


class TestApproval(unittest.TestCase):
    def test_submit_idempotent(self):
        q = ApprovalQueue()
        r1 = q.submit("s", "r", ASK)
        r2 = q.submit("s", "r", ASK)
        self.assertEqual(r1.rid, r2.rid)

    def test_approve(self):
        q = ApprovalQueue()
        r = q.submit("s", "r")
        self.assertTrue(q.approve(r.rid))
        self.assertEqual(q.resolve(r.rid), "approved")
        self.assertFalse(q.approve(r.rid))

    def test_reject(self):
        q = ApprovalQueue()
        r = q.submit("s", "r")
        self.assertTrue(q.reject(r.rid))
        self.assertEqual(q.resolve(r.rid), "rejected")

    def test_expire(self):
        q = ApprovalQueue(ttl_seconds=0)
        r = q.submit("s", "r")
        self.assertEqual(q.resolve(r.rid, now=r.created_at + 1), "expired")

    def test_missing(self):
        self.assertEqual(ApprovalQueue().resolve("nope"), "missing")

    def test_pending(self):
        q = ApprovalQueue()
        q.submit("s", "r")
        self.assertEqual(len(q.pending()), 1)

    def test_snapshot(self):
        q = ApprovalQueue()
        q.submit("s", "r")
        self.assertEqual(len(q.snapshot()), 1)

    def test_gate_allow_when_approved(self):
        q = ApprovalQueue()
        g = ApprovalGate(q)
        d = Decision(ASK, ("需确认",), "CNF-01", "")
        r = q.submit("sub", "CNF-01", ASK)
        q.approve(r.rid)
        self.assertEqual(g.gate("sub", d).verdict, ALLOW)

    def test_gate_keep_ask(self):
        g = ApprovalGate()
        d = Decision(ASK, ("需确认",), "CNF-01", "")
        self.assertEqual(g.gate("sub", d).verdict, ASK)

    def test_gate_passthrough(self):
        g = ApprovalGate()
        d = Decision(DENY, ("no",), "R", "")
        self.assertEqual(g.gate("sub", d).verdict, DENY)

    def test_request_id_stable(self):
        self.assertEqual(request_id("a", "b", "ask"), request_id("a", "b", "ask"))


class TestChoose(unittest.TestCase):
    def _plan(self, name, summary, tags, action="goto"):
        t = """---
name: %s
version: 1.0.0
summary: %s
tags: [%s]
---

```json
[{"action": "goto", "target": "https://a.example/"}]
```
""" % (name, summary, tags)
        return compile_skill(t)

    def test_score_name(self):
        p = self._plan("login-checkout", "登录", "login")
        h = score(p, "帮我 login-checkout 一下")
        self.assertGreater(h.score, 0)

    def test_route_top(self):
        p1 = self._plan("alpha", "搜索", "search")
        p2 = self._plan("beta", "支付", "pay")
        top, hits = route([p1, p2], "我想搜索一下")
        self.assertEqual(top.name, "alpha")

    def test_route_threshold(self):
        p = self._plan("alpha", "搜索", "search")
        top, _ = route([p], "完全无关的话", threshold=999)
        self.assertEqual(top.name, "")

    def test_route_empty(self):
        top, hits = route([], "x")
        self.assertEqual(top.name, "")
        self.assertEqual(hits, [])

    def test_tiebreak(self):
        p1 = self._plan("zeta", "搜索", "search")
        p2 = self._plan("alpha", "搜索", "search")
        top, hits = route([p1, p2], "搜索")
        self.assertEqual(top.name, "alpha")

    def test_registry(self):
        reg = Registry()
        reg.add(self._plan("a", "x", "t"))
        self.assertIn("a", reg)
        self.assertEqual(reg.names(), ["a"])
        self.assertEqual(len(reg), 1)

    def test_registry_missing(self):
        from contextdebt.contract.errors import NotFound
        reg = Registry()
        with self.assertRaises(NotFound):
            reg.get("nope")


if __name__ == "__main__":
    unittest.main()
