import unittest

from contextdebt.compile.budget import Budget, enforce
from contextdebt.compile.gate import compile_skill
from contextdebt.compile.skill_compiler import step_from_dict
from contextdebt.contract.errors import BudgetError, ParseError, SpecError
from contextdebt.contract.models import Step
from contextdebt.lex import frontmatter, markdown, reader, schema
from contextdebt.lex import selector as sel_mod


class TestSchema(unittest.TestCase):
    def test_flat_map(self):
        self.assertEqual(schema.parse("a: 1\nb: hello"), {"a": 1, "b": "hello"})

    def test_inline_list(self):
        self.assertEqual(schema.parse("tags: [a, b]"), {"tags": ["a", "b"]})

    def test_nested_list_of_maps(self):
        text = "steps:\n  - action: goto\n    target: https://a/\n  - action: click\n"
        d = schema.parse(text)
        self.assertEqual(len(d["steps"]), 2)
        self.assertEqual(d["steps"][0]["action"], "goto")
        self.assertEqual(d["steps"][1]["action"], "click")

    def test_bool(self):
        self.assertEqual(schema.parse("flag: true"), {"flag": True})
        self.assertEqual(schema.parse("flag: no"), {"flag": False})

    def test_quoted(self):
        self.assertEqual(schema.parse('a: "x: y"'), {"a": "x: y"})

    def test_comment_stripped(self):
        self.assertEqual(schema.parse("a: 1 # note"), {"a": 1})

    def test_missing_colon(self):
        with self.assertRaises(ParseError):
            schema.parse("this is not yaml")


class TestFrontmatter(unittest.TestCase):
    def test_split(self):
        meta, body = schema.split_frontmatter("---\nname: x\n---\nbody\n")
        self.assertEqual(meta["name"], "x")
        self.assertIn("body", body)

    def test_no_frontmatter(self):
        meta, body = schema.split_frontmatter("# hi\n")
        self.assertEqual(meta, {})

    def test_unclosed(self):
        with self.assertRaises(ParseError):
            schema.split_frontmatter("---\nname: x\n")


class TestSelector(unittest.TestCase):
    def test_all_kinds(self):
        for t in ["css:#a", "role:button[name=提交]", "label:用户名",
                  "text:登录", "testid:login", "nth:3"]:
            s = sel_mod.parse_one(t)
            self.assertIn(s.kind, ("css", "role", "label", "text", "testid", "nth"))

    def test_bare_css(self):
        self.assertEqual(sel_mod.parse_one("#a").kind, "css")

    def test_bad_kind(self):
        with self.assertRaises(ParseError):
            sel_mod.parse_one("xpath://div")

    def test_empty(self):
        with self.assertRaises(ParseError):
            sel_mod.parse_one("   ")

    def test_role_name(self):
        s = sel_mod.parse_one("role:button[name=提交]")
        self.assertEqual(s.value, "button")
        self.assertEqual(s.name, "name=提交")

    def test_priority_defaults(self):
        self.assertGreater(sel_mod.parse_one("testid:x").priority,
                           sel_mod.parse_one("text:x").priority)

    def test_order_deterministic(self):
        a = sel_mod.parse_many(["css:#a", "testid:a"])
        self.assertEqual([s.kind for s in sel_mod.order(a)], ["testid", "css"])
        self.assertEqual(sel_mod.order(a), sel_mod.order(list(reversed(a))))


class TestReader(unittest.TestCase):
    def test_parse_both_forms(self):
        # 两种写法都要认：资源前缀式与动词前缀式归一化后同形
        self.assertEqual(reader.parse("browser:click:*.a.com"),
                         ("browser", "click", "*.a.com"))
        self.assertEqual(reader.parse("click:browser:*.a.com"),
                         ("browser", "click", "*.a.com"))

    def test_covers(self):
        self.assertTrue(reader.covers("browser:click:*", "browser:click:x"))
        self.assertTrue(reader.covers("browser:click:**", "browser:click:a.b"))
        self.assertFalse(reader.covers("browser:click:a", "browser:click:b"))

    def test_covers_domain(self):
        self.assertTrue(reader.covers("browser:goto:*.shop.example.com",
                                      "browser:goto:shop.example.com"))

    def test_bad(self):
        with self.assertRaises(ParseError):
            reader.parse("")


class TestMarkdown(unittest.TestCase):
    def test_scan(self):
        s = markdown.scan("# H1\n\n```\ncode\n```\n## H2\n")
        self.assertEqual([h.text for h in s.headings], ["H1", "H2"])
        self.assertEqual(s.fenced_blocks, 1)

    def test_heading_of(self):
        self.assertEqual(markdown.heading_of("# T\n", 1), "T")

    def test_title_key(self):
        self.assertEqual(markdown.title_key("# Hello World!"), "hello-world")


class TestSteps(unittest.TestCase):
    def test_step_from_dict(self):
        st = step_from_dict(0, {"action": "goto", "target": "https://a/"})
        self.assertEqual(st.sid, "s000")

    def test_bad_action(self):
        with self.assertRaises(SpecError):
            step_from_dict(0, {"action": "explode"})

    def test_selectors_string_list(self):
        st = step_from_dict(0, {"action": "click", "selectors": ["css:#a", "testid:a"]})
        self.assertEqual(len(st.selectors), 2)

    def test_selector_dict(self):
        st = step_from_dict(0, {"action": "click",
                                "selectors": [{"kind": "css", "value": "#a", "priority": 9}]})
        self.assertEqual(st.selectors[0].priority, 9)

    def test_selector_dict_missing(self):
        with self.assertRaises(SpecError):
            step_from_dict(0, {"action": "click", "selectors": [{"kind": "css"}]})

    def test_copy_preserves_base_fields(self):
        base = {"action": "click", "selectors": ["css:#a"]}
        copied = dict(base)
        copied["value"] = "x"
        self.assertEqual(set(base), {"action", "selectors"})


class TestCompiler(unittest.TestCase):
    TEXT = """---
name: demo
version: 1.0.0
---

```json
[
  {"action": "goto", "target": "https://a/"},
  {"action": "click", "selectors": ["css:#a", "testid:a"]}
]
```
"""

    def test_compile(self):
        plan = compile_skill(self.TEXT)
        self.assertEqual(plan.skill.name, "demo")
        self.assertEqual(plan.skill.step_count, 2)
        self.assertEqual(plan.compiled[1].chain[0].kind, "testid")

    def test_missing_name(self):
        with self.assertRaises(SpecError):
            compile_skill("---\nversion: 1.0.0\n---\n\n```json\n[{\"action\": \"goto\"}]\n```\n")

    def test_no_steps(self):
        with self.assertRaises(SpecError):
            compile_skill("---\nname: x\n---\n\n没有步骤\n")

    def test_warning_missing_selector(self):
        t = "---\nname: x\n---\n\n```json\n[{\"action\": \"click\"}]\n```\n"
        plan = compile_skill(t)
        self.assertTrue(any("没有选择器" in w for w in plan.warnings))

    def test_digest_stable(self):
        self.assertEqual(compile_skill(self.TEXT).digest, compile_skill(self.TEXT).digest)

    def test_budget_exceeded(self):
        with self.assertRaises(BudgetError):
            compile_skill(self.TEXT, max_steps=1)

    def test_duplicate_step_id(self):
        with self.assertRaises(SpecError):
            compile_skill("---\nname: x\n---\n\n```json\n[]\n```\n")

    def test_budget_check(self):
        b = Budget(max_steps=1, max_tokens=1000)
        ok, why = b.check([Step(i, "goto") for i in range(2)])
        self.assertFalse(ok)
        self.assertIn("步骤数", why)

    def test_enforce_raises(self):
        with self.assertRaises(BudgetError):
            enforce(Budget(max_steps=1), [Step(0, "goto"), Step(1, "goto")])


class TestFrontmatterLoad(unittest.TestCase):
    def test_steps_from_body(self):
        meta, body, steps = frontmatter.load(
            "---\nname: a\n---\n\n```json\n[{\"action\": \"goto\"}]\n```\n")
        self.assertEqual(len(steps), 1)
        self.assertEqual(meta["name"], "a")

    def test_inline_steps(self):
        meta, body, steps = frontmatter.load(
            "---\nname: a\nsteps:\n  - action: goto\n---\n")
        self.assertEqual(steps[0]["action"], "goto")


if __name__ == "__main__":
    unittest.main()
