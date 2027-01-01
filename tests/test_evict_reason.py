"""逐出四道防线 / 推理链三维审计 的单元测试。"""

from __future__ import annotations

import os
import tempfile
import unittest

from contextdebt.debt import DebtItem, DebtStore
from contextdebt.evict import (
    Evictor, SnapshotStore, compress_prefix, is_overflow_error,
    recover_overflow, rollback_to, rollback_if_metrics_worse,
    truncate_args, truncate_text,
)
from contextdebt.evict.summary import NEVER_COMPACT, build_summary
from contextdebt.evict.guard_protect import ProtectedState
from contextdebt.evict.ledger_bridge import record_eviction
from contextdebt.ledger import Ledger
from contextdebt.reason import (
    Belief, Claim, TraceStep, grade_trace, score_coherence,
    score_grounding, score_temporal,
)
from contextdebt.reason.trace import parse_trace, steps_from_ledger


class TestCompress(unittest.TestCase):
    def test_keep_tail(self):
        items = [{"id": "i%d" % i, "kind": "assistant", "text": "msg %d" % i,
                  "tokens": 10} for i in range(6)]
        r = compress_prefix(items, keep_tail=2)
        self.assertEqual(len(r.kept), 2)
        self.assertEqual(len(r.dropped), 4)
        self.assertGreater(r.reclaimed, 0)

    def test_no_compression_when_short(self):
        items = [{"id": "a", "kind": "user", "text": "hi", "tokens": 5}]
        r = compress_prefix(items, keep_tail=5)
        self.assertEqual(r.dropped, [])

    def test_summary_sections(self):
        items = [{"id": "a", "kind": "user", "text": "goal", "tokens": 5},
                 {"id": "b", "kind": "assistant", "text": "did", "tokens": 5}]
        r = compress_prefix(items, keep_tail=0)
        s = r.summary
        self.assertTrue(s.intent)
        self.assertTrue(s.summary)
        self.assertIn("SESSION INTENT", s.text)

    def test_build_summary_target(self):
        by = {"intent": ["a", "b"], "summary": ["c"], "artifacts": [], "next_steps": []}
        sb = build_summary(by, target=1)
        # 四节标题有固定开销，压到最小形态即可（各节最多保留 0 条）
        self.assertLessEqual(len(sb.intent) + len(sb.summary), 2)
        self.assertEqual(len(sb.artifacts), 0)


class TestEvictor(unittest.TestCase):
    def test_evict_large_tool(self):
        ev = Evictor(threshold=1000)
        items = [{"id": "big", "kind": "tool", "tokens": 5000},
                 {"id": "small", "kind": "tool", "tokens": 100},
                 {"id": "u", "kind": "user", "tokens": 9000}]
        p = ev.plan(items)
        self.assertEqual([i["id"] for i in p.evict], ["big"])
        self.assertEqual(p.reclaimed, 5000)

    def test_pinned_not_evicted(self):
        ev = Evictor(threshold=10)
        items = [{"id": "p", "kind": "tool", "tokens": 5000, "pin": True}]
        p = ev.plan(items)
        self.assertEqual(p.evict, [])

    def test_apply_to_store(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=5000, seq=0))
        s.put(DebtItem(kind="tool", tokens=100, seq=1))
        p = Evictor(threshold=1000).apply(s)
        self.assertEqual(len(p.evict), 1)
        self.assertEqual(len(s.live()), 1)


class TestTruncate(unittest.TestCase):
    def test_truncate_text(self):
        t = truncate_text("a" * 100, 20)
        self.assertEqual(len(t), 20)
        self.assertIn("…", t)

    def test_truncate_args(self):
        out = truncate_args({"content": "x" * 2000, "name": "f"})
        self.assertLess(len(out["content"]), 2000)
        self.assertIn("_truncated", out)
        self.assertEqual(out["name"], "f")

    def test_short_args_untouched(self):
        out = truncate_args({"a": "ok"})
        self.assertEqual(out, {"a": "ok"})


class TestOverflow(unittest.TestCase):
    def test_detect(self):
        self.assertTrue(is_overflow_error("context_length_exceeded"))
        self.assertTrue(is_overflow_error("Error: maximum context length is 128k"))
        self.assertFalse(is_overflow_error("rate limit"))

    def test_recover_retries_once(self):
        calls = {"n": 0, "compressed": 0}

        def fn():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("context_length_exceeded")
            return "ok"

        def compress():
            calls["compressed"] += 1

        out = recover_overflow(fn, compress)
        self.assertTrue(out["ok"])
        self.assertEqual(calls["compressed"], 1)
        self.assertEqual(out["attempts"], 2)

    def test_non_overflow_no_retry(self):
        calls = {"n": 0}

        def fn():
            calls["n"] += 1
            raise RuntimeError("boom")

        out = recover_overflow(fn, lambda: None)
        self.assertFalse(out["ok"])
        self.assertEqual(calls["n"], 1)


class TestSnapshotRollback(unittest.TestCase):
    def test_capture_and_rollback(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=100, seq=0))
        s.put(DebtItem(kind="tool", tokens=100, seq=1))
        snaps = SnapshotStore()
        snap = snaps.take(s)
        self.assertEqual(len(snap.items), 2)
        s.evict(s.live()[0].id)
        self.assertEqual(len(s.live()), 1)
        rr = rollback_to(s, snap)
        self.assertTrue(rr.ok)
        self.assertEqual(len(s.live()), 2)

    def test_rollback_if_worse(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=100, seq=0))
        snap = SnapshotStore().take(s)
        out = rollback_if_metrics_worse(s, snap, {"snr": 0.9}, {"snr": 0.3})
        self.assertTrue(out["rolled_back"])

    def test_rollback_if_better(self):
        s = DebtStore()
        s.put(DebtItem(kind="tool", tokens=100, seq=0))
        snap = SnapshotStore().take(s)
        out = rollback_if_metrics_worse(s, snap, {"snr": 0.3}, {"snr": 0.9})
        self.assertFalse(out["rolled_back"])


class TestGuardProtect(unittest.TestCase):
    def test_never_compact_list(self):
        self.assertIn("plan_mode_state", NEVER_COMPACT)

    def test_touch_protected_detected(self):
        from contextdebt.evict.guard_protect import would_touch_protected
        st = ProtectedState()
        hit = would_touch_protected({"touched": ["plan_mode_state", "other"]}, st)
        self.assertEqual(hit, ["plan_mode_state"])


class TestLedgerBridge(unittest.TestCase):
    def test_record_eviction(self):
        led = Ledger()
        r = record_eviction(led, id="x", tokens=5, reason="big")
        self.assertTrue(r["recorded"])
        self.assertEqual(len(led.entries), 1)
        ok, _ = led.verify()
        self.assertTrue(ok)


class TestReason(unittest.TestCase):
    def test_grounding_ok(self):
        steps = [TraceStep(turn=1, observation="found 3 docs",
                           claims=[Claim(turn=1, text="found", evidence="found 3 docs")])]
        sc = score_grounding(steps)
        self.assertEqual(sc.score, 1.0)

    def test_grounding_bad(self):
        steps = [TraceStep(turn=1, observation="nothing here",
                           claims=[Claim(turn=1, text="seen x", evidence="x")])]
        sc = score_grounding(steps)
        self.assertLess(sc.score, 1.0)

    def test_coherence_match(self):
        steps = [TraceStep(turn=1, reasoning="搜索文档", action="search")]
        self.assertEqual(score_coherence(steps).score, 1.0)

    def test_coherence_mismatch(self):
        steps = [TraceStep(turn=1, reasoning="搜索文档", action="delete")]
        self.assertEqual(score_coherence(steps).score, 0.0)

    def test_temporal_stale(self):
        steps = [TraceStep(turn=1, ok=False,
                           belief=Belief(turn=1, key="login", value="maybe")),
                 TraceStep(turn=2, belief=Belief(turn=2, key="login", value="maybe"))]
        self.assertLess(score_temporal(steps).score, 1.0)

    def test_temporal_updated(self):
        steps = [TraceStep(turn=1, ok=False,
                           belief=Belief(turn=1, key="login", value="maybe")),
                 TraceStep(turn=2, belief=Belief(turn=2, key="login", value="done", stale=False))]
        self.assertEqual(score_temporal(steps).score, 1.0)

    def test_grade_trace(self):
        steps = [TraceStep(turn=1, reasoning="search", action="search",
                           observation="found", ok=True,
                           claims=[Claim(turn=1, text="found", evidence="found")])]
        rep = grade_trace(steps)
        self.assertGreater(rep.total, 0.5)
        self.assertIn(rep.grade, "ABC")

    def test_empty_trace(self):
        rep = grade_trace([])
        self.assertEqual(rep.grade, "D")
        self.assertIn("empty_trace", rep.labels)

    def test_parse_trace(self):
        steps = parse_trace([{"turn": 1, "reasoning": "search", "action": "search"}])
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].action, "search")

    def test_steps_from_ledger(self):
        led = Ledger()
        led.extend("step", "do thing", verdict="allow", extra={"action": "click"})
        steps = steps_from_ledger(led.entries)
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].action, "click")


if __name__ == "__main__":
    unittest.main()
