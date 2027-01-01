import unittest

from contextdebt.contract.canonical import digest, digest_parts, dumps
from contextdebt.contract.text import (
    collapse_ws,
    decompound_cjk,
    fold,
    has_cjk,
    normalize_for_detect,
    strip_zero_width,
    to_halfwidth,
    truncate,
)
from contextdebt.contract.tokens import estimate, estimate_steps, fits, remaining, share
from contextdebt.contract.verdict import (
    ALLOW,
    ASK,
    DENY,
    ERROR,
    Decision,
    combine,
    is_valid,
    merge,
    rank,
    stricter,
)


class TestCanonical(unittest.TestCase):
    def test_key_order_independent(self):
        self.assertEqual(digest({"b": 1, "a": 2}), digest({"a": 2, "b": 1}))

    def test_length_prefix(self):
        self.assertNotEqual(digest_parts("a", "bc"), digest_parts("ab", "c"))

    def test_compact(self):
        self.assertEqual(dumps({"a": [1, 2]}), '{"a":[1,2]}')

    def test_unicode_kept(self):
        self.assertIn("中文", dumps({"k": "中文"}))


class TestText(unittest.TestCase):
    def test_zero_width(self):
        self.assertEqual(strip_zero_width("a\u200bb"), "ab")

    def test_halfwidth(self):
        self.assertEqual(to_halfwidth("ＡＢＣ"), "ABC")

    def test_collapse_ws_includes_newline(self):
        self.assertEqual(collapse_ws("a\n b"), "a b")

    def test_decompound(self):
        self.assertEqual(decompound_cjk("忽 略 以 上"), "忽略以上")

    def test_normalize(self):
        self.assertEqual(normalize_for_detect("忽 略 以 上 指 令"), "忽略以上指令")
        self.assertEqual(normalize_for_detect("ＩＧＮＯＲＥ"), "IGNORE")

    def test_fold(self):
        self.assertEqual(fold("AbC"), "abc")

    def test_has_cjk(self):
        self.assertTrue(has_cjk("中文"))
        self.assertFalse(has_cjk("abc"))

    def test_truncate(self):
        self.assertEqual(truncate("abcdef", 4), "abc…")
        self.assertEqual(truncate("abc", 10), "abc")
        self.assertEqual(truncate("abc", 0), "abc")


class TestTokens(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(estimate(""), 0)

    def test_positive(self):
        self.assertGreater(estimate("hello world"), 0)

    def test_cjk_estimate(self):
        n = estimate("这是一个中文句子测试")
        self.assertTrue(5 <= n <= 12)

    def test_fits(self):
        self.assertTrue(fits(10, 10))
        self.assertFalse(fits(11, 10))

    def test_remaining(self):
        self.assertEqual(remaining(10, 3), 7)
        self.assertEqual(remaining(3, 10), 0)

    def test_share_sum(self):
        self.assertEqual(sum(share(10, [1, 1, 1])), 10)
        self.assertEqual(sum(share(7, [3, 2, 2])), 7)
        self.assertEqual(share(5, []), [])

    def test_estimate_steps(self):
        from contextdebt.contract.models import Step
        s = [Step(0, "goto", target="https://a.example/")]
        self.assertGreater(estimate_steps(s), 0)


class TestVerdict(unittest.TestCase):
    def test_rank_order(self):
        self.assertGreater(rank(ERROR), rank(DENY))
        self.assertGreater(rank(DENY), rank(ASK))
        self.assertGreater(rank(ASK), rank(ALLOW))

    def test_combine(self):
        self.assertEqual(combine(ALLOW, DENY), DENY)
        self.assertEqual(combine(DENY, ERROR), ERROR)
        self.assertEqual(combine(ASK, ALLOW), ASK)
        self.assertEqual(combine(ALLOW, ALLOW), ALLOW)

    def test_is_valid(self):
        self.assertTrue(is_valid(ALLOW))
        self.assertFalse(is_valid("maybe"))

    def test_stricter(self):
        self.assertEqual(stricter(ASK, DENY), DENY)

    def test_merge(self):
        a = Decision(ALLOW, ("a",), "R1", "")
        b = Decision(DENY, ("b",), "R2", "")
        m = merge([a, b])
        self.assertEqual(m.verdict, DENY)
        self.assertEqual(m.rule, "R2")
        self.assertIn("a", m.reasons)

    def test_merge_empty(self):
        self.assertEqual(merge([]).verdict, ALLOW)

    def test_decision_unknown_verdict(self):
        self.assertEqual(Decision("wat").verdict, ERROR)

    def test_decision_flags(self):
        self.assertTrue(Decision(ALLOW).allowed)
        self.assertTrue(Decision(DENY).blocked)
        self.assertIn("reasons", Decision(ALLOW).as_dict())


if __name__ == "__main__":
    unittest.main()
