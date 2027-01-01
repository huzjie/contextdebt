"""指标 / 衰减曲线 / 时间线单元测试。"""

from __future__ import annotations

import unittest

from contextdebt.decay import (
    CURVES, DecayCurve, build_timeline, curve_for, decay_at, decay_factor,
    expiry_of, is_expired, next_expiry, schedule_expiries,
)
from contextdebt.decay.curve import curve_for as cf
from contextdebt.metrics import (
    MetricsCollector, effective_token_usage, evaluate, prefix_stability,
    quality_score, signal_noise_ratio,
)
from contextdebt.metrics.pps import pps_tokens
from contextdebt.metrics.snr import snr_report


class TestSnr(unittest.TestCase):
    def test_all_signal(self):
        items = [{"id": "a", "tokens": 100, "score": 1.0}]
        self.assertEqual(signal_noise_ratio(items), 1.0)

    def test_half(self):
        items = [{"tokens": 100, "score": 1.0}, {"tokens": 100, "score": 0.0}]
        self.assertEqual(signal_noise_ratio(items), 0.5)

    def test_empty(self):
        self.assertEqual(signal_noise_ratio([]), 0.0)

    def test_token_weighted(self):
        items = [{"tokens": 900, "score": 0.0}, {"tokens": 100, "score": 1.0}]
        self.assertAlmostEqual(signal_noise_ratio(items), 0.1)

    def test_report_noisy(self):
        r = snr_report([{"id": "n", "tokens": 10000, "score": 0.0},
                        {"id": "s", "tokens": 100, "score": 1.0}])
        self.assertFalse(r["ok"])
        self.assertEqual(r["noisy"][0]["id"], "n")


class TestEtu(unittest.TestCase):
    def test_pinned_counts_as_used(self):
        items = [{"id": "a", "tokens": 100, "pin": True, "access_count": 0}]
        self.assertEqual(effective_token_usage(items), 1.0)

    def test_dead_item_lowers_etu(self):
        items = [{"id": "a", "tokens": 100, "access_count": 0},
                 {"id": "b", "tokens": 100, "access_count": 2}]
        self.assertEqual(effective_token_usage(items), 0.5)

    def test_empty(self):
        self.assertEqual(effective_token_usage([]), 0.0)

    def test_explicit_used_tokens(self):
        items = [{"id": "a", "tokens": 100, "used_tokens": 30}]
        self.assertEqual(effective_token_usage(items), 0.3)


class TestPps(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(prefix_stability("abcdef", "abcdef"), 1.0)

    def test_prefix(self):
        self.assertAlmostEqual(prefix_stability("abcdef", "abcxyz"), 0.5)

    def test_no_common(self):
        self.assertEqual(prefix_stability("abc", "xyz"), 0.0)

    def test_tokens(self):
        self.assertEqual(pps_tokens(["a", "b", "c"], ["a", "b", "d"]), 0.666667)


class TestQuality(unittest.TestCase):
    def test_grade_a(self):
        q = quality_score(0.9, 0.9, 0.9)
        self.assertEqual(q.grade, "A")

    def test_grade_weights(self):
        q = quality_score(1.0, 0.0, 0.0)
        self.assertAlmostEqual(q.total, 0.45)

    def test_evaluate_labels(self):
        rep = evaluate([{"id": "a", "tokens": 100, "score": 0.0, "pin": True}],
                       prefix_a="abc", prefix_b="xyz")
        self.assertIn("low_snr", rep.labels)
        self.assertIn("unstable_prefix", rep.labels)

    def test_evaluate_good(self):
        rep = evaluate([{"id": "a", "tokens": 100, "score": 1.0, "access_count": 1}],
                       prefix_a="abcdef", prefix_b="abcdef")
        self.assertEqual(rep.labels, [])
        self.assertTrue(rep.quality.total > 0.8)


class TestCollector(unittest.TestCase):
    def test_summary(self):
        c = MetricsCollector()
        c.record("snr", 0.3)
        c.record("snr", 0.9)
        c.record("etu", 0.5)
        s = c.summary()
        self.assertEqual(s["snr"]["count"], 2)
        self.assertAlmostEqual(s["snr"]["mean"], 0.6)
        self.assertEqual(c.names(), ["snr", "etu"])

    def test_feed_and_counters(self):
        c = MetricsCollector()
        n = c.feed([{"name": "snr", "value": 0.1, "labels": ["low"]},
                    {"name": "snr", "value": 0.2}])
        self.assertEqual(n, 2)
        self.assertEqual(c.counters(), {"low": 1})


class TestDecay(unittest.TestCase):
    def test_exponential_half(self):
        c = DecayCurve("exponential", half_life=10.0)
        self.assertAlmostEqual(decay_at(10.0, c), 0.5, places=5)

    def test_never(self):
        self.assertEqual(decay_at(999, "never"), 1.0)

    def test_linear(self):
        c = DecayCurve("linear", ttl=20.0)
        self.assertAlmostEqual(decay_at(20.0, c), 0.0, places=5)

    def test_step(self):
        c = DecayCurve("step", ttl=10.0)
        self.assertEqual(decay_at(5.0, c), 1.0)
        self.assertEqual(decay_at(11.0, c), 0.0)

    def test_expiry_of(self):
        c = DecayCurve("exponential", half_life=10.0)
        self.assertEqual(expiry_of(0.0, c), 30.0)
        self.assertEqual(expiry_of(0.0, DecayCurve("linear", ttl=5.0)), 5.0)

    def test_is_expired(self):
        c = DecayCurve("exponential", half_life=10.0)
        d = is_expired(100.0, 0.0, c)
        self.assertTrue(d.expired)
        self.assertFalse(is_expired(5.0, 0.0, c).expired)

    def test_curve_registry(self):
        self.assertIn("normal", CURVES)
        with self.assertRaises(KeyError):
            cf("no-such-curve")


class TestScheduleTimeline(unittest.TestCase):
    def test_schedule(self):
        rows = [{"id": "a", "created_at": 0.0, "expires": 5.0},
                {"id": "b", "created_at": 0.0, "expires": 50.0}]
        sch = schedule_expiries(rows, 10.0, DecayCurve("exponential", half_life=10.0))
        self.assertEqual(sch.expires, 1)
        self.assertEqual(sch.next_at, 50.0)

    def test_next_expiry_none(self):
        self.assertIsNone(next_expiry(10.0, [{"at": 5.0}]))

    def test_timeline_sort(self):
        t = build_timeline([{"at": 3.0, "kind": "b"}, {"at": 1.0, "kind": "a"},
                            {"at": 2.0, "kind": "c"}])
        self.assertEqual([e.kind for e in t.events], ["a", "c", "b"])
        self.assertEqual(t.duration, 2.0)
        self.assertTrue(t.digest())


if __name__ == "__main__":
    unittest.main()
