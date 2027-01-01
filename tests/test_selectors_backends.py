import unittest

from contextdebt.backends.memory import MemoryBackend
from contextdebt.backends.registry import get, names
from contextdebt.compile.gate import compile_skill
from contextdebt.contract.errors import BackendError, NotFound
from contextdebt.contract.models import Selector, Step
from contextdebt.selectors import chain, compile as selc

SITE = {
    "pages": {
        "https://a.example/": {
            "title": "A", "text": "首页 搜索",
            "nodes": [
                {"id": "q", "tag": "input", "text": "", "role": "textbox",
                 "attrs": {"data-testid": "q", "label": "搜索"},
                 "sel": ["testid:q", "css:#q", "label:搜索"]},
                {"id": "btn", "tag": "button", "text": "提交", "role": "button",
                 "sel": ["testid:btn", "css:#btn"]},
                {"id": "toast", "tag": "div", "text": "成功",
                 "sel": ["testid:toast"]},
            ],
        },
        "https://a.example/next": {"title": "N", "text": "下一页", "nodes": []},
    }
}


class TestChain(unittest.TestCase):
    def test_priority_sort(self):
        st = Step(0, "click", selectors=(Selector("css", "#a"), Selector("testid", "a")))
        ch = chain.build(st)
        self.assertEqual(ch[0].kind, "testid")

    def test_empty(self):
        self.assertEqual(chain.build(Step(0, "click")), [])

    def test_fallback_key(self):
        self.assertEqual(chain.fallback_key(Selector("role", "button", 70, "name=提交")),
                         "role:button[name=提交]")
        self.assertEqual(chain.fallback_key(Selector("text", "登录")), "text:登录")

    def test_describe(self):
        st = Step(0, "click", selectors=(Selector("css", "#a"),))
        self.assertIn("css", chain.describe(chain.build(st)))

    def test_degraded(self):
        self.assertTrue(chain.degraded([Selector("css", "a"), Selector("text", "a")], 1))
        self.assertFalse(chain.degraded([Selector("css", "a")], 0))

    def test_primary(self):
        self.assertEqual(chain.primary([]), None)


class TestCompile(unittest.TestCase):
    def test_compile_step(self):
        st = Step(0, "click", selectors=(Selector("css", "#a"), Selector("testid", "a")))
        c = selc.compile_step(st)
        self.assertEqual(c.chain[0].kind, "testid")
        self.assertIn("主选择器", c.note)

    def test_no_selector_note(self):
        c = selc.compile_step(Step(0, "goto", target="https://a/"))
        self.assertEqual(c.chain, ())

    def test_fragile_count(self):
        steps = [selc.compile_step(Step(0, "click", selectors=(Selector("css", "#a"),)))]
        self.assertEqual(selc.fragile_count(steps), 1)


class TestMemoryBackend(unittest.TestCase):
    def setUp(self):
        self.be = MemoryBackend(SITE)

    def test_goto(self):
        p = self.be.goto("https://a.example/")
        self.assertEqual(p.title, "A")
        self.assertEqual(len(p.nodes), 3)

    def test_goto_missing(self):
        with self.assertRaises(NotFound):
            self.be.goto("https://missing/")

    def test_click(self):
        self.be.goto("https://a.example/")
        r = self.be.click("testid:btn")
        self.assertTrue(r["ok"])
        self.assertIn("testid:btn", self.be.clicks)

    def test_fill(self):
        self.be.goto("https://a.example/")
        self.be.fill("testid:q", "hello")
        self.assertEqual(self.be.extract("testid:q", "value"), "hello")

    def test_match_testid(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.exists("testid:q"))

    def test_match_css(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.exists("css:#q"))

    def test_match_label(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.exists("label:搜索"))

    def test_match_role(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.exists("role:button"))

    def test_missing_selector(self):
        self.be.goto("https://a.example/")
        self.assertFalse(self.be.exists("testid:nope"))

    def test_extract_text(self):
        self.be.goto("https://a.example/")
        self.assertEqual(self.be.extract("testid:toast", "text"), "成功")

    def test_count(self):
        self.be.goto("https://a.example/")
        self.assertEqual(self.be.count("testid:toast"), 1)

    def test_check(self):
        self.be.goto("https://a.example/")
        self.be.check("testid:btn", True)
        self.assertEqual(self.be.checked["testid:btn"], True)

    def test_select(self):
        self.be.goto("https://a.example/")
        self.be.select("testid:q", "x")
        self.assertEqual(self.be.extract("testid:q", "value"), "x")

    def test_press(self):
        self.be.goto("https://a.example/")
        r = self.be.press("testid:q", "Enter")
        self.assertEqual(r["key"], "Enter")

    def test_hover(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.hover("testid:btn")["ok"])

    def test_scroll(self):
        self.assertTrue(self.be.scroll("600")["ok"])

    def test_wait_for(self):
        self.be.goto("https://a.example/")
        self.assertTrue(self.be.wait_for("testid:btn")["ok"])

    def test_snapshot_restore(self):
        self.be.goto("https://a.example/")
        s = self.be.snapshot()
        self.be.goto("https://a.example/next")
        self.be.restore(s)
        self.assertEqual(self.be.url, "https://a.example/")

    def test_goto_click_navigation(self):
        self.be.goto("https://a.example/")
        n = self.be._match_node("testid:btn")
        self.assertIsNotNone(n)

    def test_screenshot(self):
        self.assertEqual(self.be.screenshot("x.png"), "x.png")


class TestRegistryBackend(unittest.TestCase):
    def test_get_memory(self):
        self.assertIsInstance(get("memory"), MemoryBackend)

    def test_unknown(self):
        with self.assertRaises(BackendError):
            get("nope")

    def test_names(self):
        self.assertIn("memory", names())


if __name__ == "__main__":
    unittest.main()
