"""债模型 / 引擎 / 存储的单元测试。"""

from __future__ import annotations

import os
import tempfile
import unittest

from contextdebt.debt import DebtItem, DebtScope, DebtStore, DebtEngine
from contextdebt.debt.engine import decide_compaction, debt_score


class TestDebtItem(unittest.TestCase):
    def test_defaults(self):
        it = DebtItem(kind="assistant", tokens=10, seq=1)
        self.assertEqual(it.id, "assistant@1")
        self.assertFalse(it.pin)
        self.assertTrue(it.is_evictable)

    def test_system_user_pinned_by_default(self):
        self.assertTrue(DebtItem(kind="system", tokens=1).pin)
        self.assertTrue(DebtItem(kind="user", tokens=1).pin)
        self.assertFalse(DebtItem(kind="user", tokens=1).is_evictable)

    def test_unknown_kind_raises(self):
        with self.assertRaises(ValueError):
            DebtItem(kind="bogus")

    def test_negative_tokens_clamped(self):
        self.assertEqual(DebtItem(kind="note", tokens=-5).tokens, 0)

    def test_touch_increments(self):
        it = DebtItem(kind="tool", tokens=10, seq=3)
        it.touch(12.5)
        self.assertEqual(it.atime, 12.5)
        self.assertEqual(it.access_count, 1)

    def test_expired(self):
        it = DebtItem(kind="tool", tokens=10, expires=5)
        self.assertFalse(it.expired(4))
        self.assertTrue(it.expired(6))
        self.assertFalse(DebtItem(kind="tool").expired(9999))

    def test_as_dict_roundtrip(self):
        it = DebtItem(kind="tool", text="t", tokens=3, seq=2, meta={"a": 1})
        d = it.as_dict()
        self.assertEqual(d["kind"], "tool")
        self.assertEqual(d["meta"], {"a": 1})


class TestDebtScore(unittest.TestCase):
    def test_pin_beats_everything(self):
        sc = DebtScope(budget=100, half_life=10.0)
        pin = DebtItem(kind="user", tokens=1)
        tool = DebtItem(kind="tool", tokens=1, access_count=100)
        self.assertGreater(debt_score(pin, 5.0, sc), debt_score(tool, 5.0, sc))

    def test_access_boost(self):
        sc = DebtScope(half_life=0)
        a = DebtItem(kind="tool", tokens=1, access_count=0)
        b = DebtItem(kind="tool", tokens=1, access_count=50)
        self.assertGreater(debt_score(b, 5.0, sc), debt_score(a, 5.0, sc))

    def test_recency_decay(self):
        sc = DebtScope(half_life=10.0)
        old = DebtItem(kind="tool", tokens=1, atime=0.0)
        new = DebtItem(kind="tool", tokens=1, atime=100.0)
        self.assertGreater(debt_score(new, 100.0, sc), debt_score(old, 100.0, sc))

    def test_poison_penalty(self):
        sc = DebtScope(half_life=0)
        ok = DebtItem(kind="tool", tokens=1)
        bad = DebtItem(kind="tool", tokens=1, poison=True)
        self.assertGreater(debt_score(ok, 0.0, sc), debt_score(bad, 0.0, sc))

    def test_expired_penalty(self):
        sc = DebtScope(half_life=0)
        a = DebtItem(kind="tool", tokens=1)
        b = DebtItem(kind="tool", tokens=1, expires=1.0)
        self.assertGreater(debt_score(a, 10.0, sc), debt_score(b, 10.0, sc))


class TestDecideCompaction(unittest.TestCase):
    def _items(self):
        return [
            DebtItem(kind="system", tokens=100, seq=0),
            DebtItem(kind="user", tokens=100, seq=1),
            DebtItem(kind="tool", tokens=5000, seq=2),
            DebtItem(kind="tool", tokens=5000, seq=3),
        ]

    def test_under_budget_allow(self):
        p = decide_compaction(self._items(), 0.0, DebtScope(budget=100000))
        self.assertEqual(p.verdict, "allow")
        self.assertEqual(p.evict, [])

    def test_over_budget_ask_evicts_lowest(self):
        p = decide_compaction(self._items(), 0.0, DebtScope(budget=5200))
        self.assertEqual(p.verdict, "ask")
        self.assertTrue(p.evict)
        self.assertGreater(p.reclaimed, 0)
        self.assertEqual(p.verdict, "ask")

    def test_pinned_over_budget_deny(self):
        items = [DebtItem(kind="system", tokens=100, seq=0),
                 DebtItem(kind="user", tokens=100, seq=1)]
        p = decide_compaction(items, 0.0, DebtScope(budget=150))
        self.assertEqual(p.verdict, "deny")
        self.assertIn("钉住", p.reasons[0])

    def test_max_evict_ratio_limits(self):
        p = decide_compaction(self._items(), 0.0,
                              DebtScope(budget=5200, max_evict_ratio=0.4))
        self.assertEqual(p.verdict, "deny")

    def test_pinned_never_evicted(self):
        p = decide_compaction(self._items(), 0.0, DebtScope(budget=5200))
        for e in p.evict:
            self.assertFalse(e.pin)


class TestDebtStore(unittest.TestCase):
    def test_put_and_state(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        self.assertEqual(s.version(), 1)
        self.assertEqual(len(s.state()), 1)

    def test_touch_records_history(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        iid = s.live()[0].id
        s.touch(iid, 5.0)
        self.assertEqual(s.state()[iid].access_count, 1)
        self.assertEqual(len(s.history(iid)), 2)

    def test_evict_and_revive(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        iid = s.live()[0].id
        s.evict(iid)
        self.assertEqual(len(s.live()), 0)
        s.revive(iid)
        self.assertEqual(len(s.live()), 1)

    def test_time_travel(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        v1 = s.version()
        s.put(DebtItem(kind="tool", tokens=20, seq=1))
        self.assertEqual(len(s.state(v1)), 1)
        self.assertEqual(s.total_tokens(v1), 10)
        self.assertEqual(s.total_tokens(), 30)

    def test_diff(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        v1 = s.version()
        s.put(DebtItem(kind="tool", tokens=20, seq=1))
        d = s.diff(v1, s.version())
        self.assertEqual(len(d["added"]), 1)

    def test_persist_and_reload(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ops.jsonl")
            s = DebtStore(p)
            s.put(DebtItem(kind="tool", tokens=7, seq=0))
            s2 = DebtStore(p)
            self.assertEqual(s2.total_tokens(), 7)

    def test_stats(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=10, seq=0))
        st = s.stats()
        self.assertEqual(st["items"], 1)
        self.assertEqual(st["live"], 1)
        self.assertEqual(st["tokens"], 10)


class TestDebtEngine(unittest.TestCase):
    def test_apply_evicts(self):
        s = DebtStore()
        for i in range(4):
            s.put(DebtItem(kind="tool", tokens=1000, seq=i))
        eng = DebtEngine(DebtScope(budget=1500))
        rep = eng.apply(s, 0.0)
        self.assertEqual(rep.verdict, "ask")
        self.assertLessEqual(s.total_tokens(), 1500)

    def test_revive(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=1000, seq=0))
        s.put(DebtItem(kind="tool", tokens=1000, seq=1))
        eng = DebtEngine(DebtScope(budget=1100))
        rep = eng.apply(s, 0.0)
        self.assertTrue(rep.evicted)
        n = eng.revive(s, [i.id for i in rep.evicted])
        self.assertEqual(n, len(rep.evicted))
        self.assertEqual(s.total_tokens(), 2000)

    def test_report_scores(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=100, seq=0))
        eng = DebtEngine(DebtScope(budget=1000))
        rep = eng.report(s.live(), 0.0)
        self.assertEqual(rep.verdict, "allow")
        self.assertEqual(len(rep.scores), 1)


if __name__ == "__main__":
    unittest.main()
