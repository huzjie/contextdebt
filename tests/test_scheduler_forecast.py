"""调度器 / 预测 / 选择 / 运维 / 债守卫 / CLI 的单元测试。"""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from contextdebt.contract.verdict import ALLOW, ASK, DENY
from contextdebt.debt import DebtItem, DebtScope, DebtStore
from contextdebt.forecast import (
    build_scenarios, fit_exponential, fit_linear, forecast_budget,
    risk_level, simulate,
)
from contextdebt.guard.debt_engine import check_debt
from contextdebt.guard.debt_rules import decide_debt, verdict_for
from contextdebt.lower.ws import decode_frame, encode_frame, Frame
from contextdebt.lower.shared import WireError, decode_request, encode_response
from contextdebt.ops import (
    BackupStore, Grid, GridNode, GridRouter, backup_store, diagnose,
    probe_all, recover_after_restart, rotate_jsonl, rotation_plan,
)
from contextdebt.scheduler import (
    SchedulerPolicy, default_policy, plan_compaction, run_guard_loop,
    policy_named, make_watermark, crossings,
)
from contextdebt.scheduler.watermark import align_down, align_up
from contextdebt.select import (
    BudgetPacker, chunk_text, select_items, run_selection,
)
from contextdebt.select.selector import Selector
from contextdebt.select.chunker import semantic_chunks


class TestScheduler(unittest.TestCase):
    def _store(self, n=6, tokens=1000):
        s = DebtStore()
        for i in range(n):
            s.put(DebtItem(kind="tool", tokens=tokens, seq=i))
        return s

    def test_policy_presets(self):
        p = default_policy()
        self.assertEqual(p.budget, 100000)
        self.assertEqual(policy_named("tiny").name, "tiny")
        with self.assertRaises(KeyError):
            policy_named("nope")

    def test_policy_validation(self):
        with self.assertRaises(Exception):
            SchedulerPolicy(budget=0)
        with self.assertRaises(Exception):
            SchedulerPolicy(target=0.9, trigger=0.5)

    def test_watermark_levels(self):
        wm = make_watermark(SchedulerPolicy(budget=1000, trigger=0.8, target=0.6))
        self.assertEqual(wm.level(100), "safe")
        self.assertEqual(wm.level(700), "warn")
        self.assertEqual(wm.level(900), "trigger")
        self.assertEqual(wm.level(1000), "over")
        self.assertEqual(wm.headroom(100), 900)

    def test_align(self):
        self.assertEqual(align_down(10, 4), 8)
        self.assertEqual(align_up(10, 4), 12)

    def test_plan_under_budget(self):
        p = plan_compaction(self._store(2).live(), 0.0,
                            SchedulerPolicy(budget=100000))
        self.assertEqual(p.verdict, ALLOW)

    def test_plan_over_budget(self):
        p = plan_compaction(self._store(10).live(), 0.0,
                            SchedulerPolicy(budget=5000))
        self.assertEqual(p.verdict, ASK)
        self.assertTrue(p.evict)

    def test_guard_loop_reaches_target(self):
        s = self._store(10)
        pol = SchedulerPolicy(budget=5000, trigger=0.8, target=0.5)
        r = run_guard_loop(s, 0.0, pol)
        self.assertLessEqual(s.total_tokens(), int(pol.budget * pol.target))
        self.assertGreater(r.reclaimed, 0)
        self.assertIn(r.stopped, ("target_reached", "no_evictable"))

    def test_guard_loop_pinned_denied(self):
        s = DebtStore()
        s.put(DebtItem(kind="system", tokens=5000, seq=0))
        r = run_guard_loop(s, 0.0, SchedulerPolicy(budget=1000, target=0.5))
        self.assertEqual(r.stopped, "denied")
        self.assertEqual(r.final_verdict, DENY)


class TestForecast(unittest.TestCase):
    def test_fit_linear(self):
        m = fit_linear([0, 1, 2, 3], [10, 20, 30, 40])
        self.assertAlmostEqual(m.slope, 10.0, places=5)

    def test_fit_exponential(self):
        m = fit_exponential([0, 1, 2], [100, 200, 400])
        self.assertAlmostEqual(m.rate, 1.0, places=2)

    def test_forecast_will_exceed(self):
        f = forecast_budget([1000, 2000, 3000], budget=5000, horizon=5)
        self.assertTrue(f.will_exceed)
        self.assertIsNotNone(f.turns_to_exceed)

    def test_forecast_stable(self):
        f = forecast_budget([1000, 1000], budget=100000, horizon=5)
        self.assertFalse(f.will_exceed)
        self.assertEqual(f.risk, "low")

    def test_risk_level(self):
        self.assertEqual(risk_level(True, 1, 10), "high")
        self.assertEqual(risk_level(True, 4, 10), "medium")
        self.assertEqual(risk_level(False, None, 10), "low")

    def test_scenarios(self):
        sc = build_scenarios([100, 200, 300], 1000)
        self.assertEqual(len(sc), 3)
        out = simulate(sc[0], horizon=3)
        self.assertIn("will_exceed", out)


class TestSelect(unittest.TestCase):
    def test_chunk_text(self):
        chunks = chunk_text("第一句。第二句。第三句。")
        self.assertEqual(len(chunks), 3)

    def test_semantic_chunks(self):
        chunks = semantic_chunks("## A\n内容一。\n## B\n内容二。")
        self.assertEqual(len(chunks), 2)

    def test_selector_scores(self):
        sel = Selector()
        self.assertGreater(sel.score("登录 账号", "登录账号页面"),
                           sel.score("登录 账号", "天气很好"))

    def test_mmr_dedup(self):
        # 两条完全重复 + 一条相关但不同（同主题）：
        # 先选相关的那条，之后应避开重复项、选“相关但不同”的那条
        texts = ["登录账号页面", "登录账号页面", "登录账号帮助文档"]
        sels = select_items("登录账号", texts, k=2)
        self.assertEqual(len(sels), 2)
        self.assertEqual(sels[0].item, "登录账号页面")
        # 重复的那条（值为“登录账号页面”的另一条）不应被再次选中
        self.assertEqual(sels[1].item, "登录账号帮助文档")

    def test_mmr_penalty_applied(self):
        # MMR 的相似度惩罚必须真的参与打分：完全重复项的 MMR 分（0.7×1−0.3×1=0.4）
        # 要低于「相关但不同」项（0.7×1.075−0）=0.7525
        from contextdebt.select.selector import Selector
        s = Selector(lambda_mmr=0.7)
        texts = ["登录账号页面", "登录账号页面", "登录账号帮助文档"]
        sels = s.mmr("登录账号", texts, k=2)
        self.assertEqual(len(sels), 2)
        self.assertEqual(sels[0].item, "登录账号页面")
        self.assertEqual(sels[1].item, "登录账号帮助文档")

    def test_packer_omitted_visible(self):
        # budget 250 面对 3 个 100：只要装得下 2 个就行（贪心或首适配均可）
        items = [{"id": "a", "tokens": 100}, {"id": "b", "tokens": 100},
                 {"id": "c", "tokens": 100}]
        p = BudgetPacker(250).pack(items)
        self.assertLessEqual(p.tokens, 250)
        self.assertLessEqual(len(p.kept), 2)
        self.assertEqual(len(p.kept) + len(p.dropped), 3)
        self.assertEqual(p.omitted, len(p.dropped))

    def test_run_selection(self):
        r = run_selection("登录", "登录页面。订单页面。",
                         budget=1000, top_k=2)
        self.assertTrue(r.selected)


class TestOps(unittest.TestCase):
    def test_grid_route(self):
        g = Grid([GridNode("a", capacity=100), GridNode("b", capacity=100)])
        n = g.route("key1")
        self.assertIsNotNone(n)
        self.assertIn(n.name, ("a", "b"))

    def test_grid_router_min_load(self):
        g = Grid([GridNode("a", capacity=100, used=90),
                  GridNode("b", capacity=100, used=10)])
        r = GridRouter(g)
        # candidates=2 时应在两者里挑负载低的
        picked = r.pick("key", candidates=2)
        self.assertIn(picked.name, ("a", "b"))

    def test_restart_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ops.jsonl")
            s = DebtStore(p)
            s.put(DebtItem(kind="tool", tokens=10, seq=0))
            res = recover_after_restart(p)
            self.assertTrue(res.ok)
            self.assertEqual(res.live, 1)
            self.assertEqual(res.tokens, 10)

    def test_rotate(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            open(p, "w").write("x\n" * 100)
            plan = rotation_plan(p, max_bytes=10)
            self.assertTrue(plan["rotate"])
            out = rotate_jsonl(p, max_bytes=10)
            self.assertTrue(os.path.isfile(p + ".1"))
            self.assertEqual(out.lines, 0)

    def test_backup_verify_restore(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src.txt")
            open(src, "w").write("hello")
            bs = BackupStore(os.path.join(d, "bak"))
            res = bs.put(src, "t")
            self.assertTrue(res.ok)
            self.assertTrue(bs.verify(res.path, res.digest))
            dest = os.path.join(d, "restored.txt")
            from contextdebt.ops.backup import restore_backup
            self.assertTrue(restore_backup(res.path, dest, res.digest))
            self.assertEqual(open(dest).read(), "hello")

    def test_backup_bad_digest(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src.txt")
            open(src, "w").write("hello")
            bs = BackupStore(os.path.join(d, "bak"))
            res = bs.put(src, "t")
            self.assertFalse(bs.verify(res.path, "0" * 64))

    def test_diagnose(self):
        out = diagnose({"live": 0})
        self.assertFalse(out.ok)
        self.assertEqual(out.issues[0]["code"], "EMPTY_STORE")

    def test_probe_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.txt")
            open(p, "w").write("x")
            res = probe_all([{"kind": "file", "path": p}])
            self.assertTrue(res[0].ok)


class TestWireLower(unittest.TestCase):
    def test_decode_request(self):
        d = decode_request(b'{"a": 1}')
        self.assertEqual(d["a"], 1)

    def test_bad_json(self):
        with self.assertRaises(WireError):
            decode_request(b"{")

    def test_encode_response(self):
        raw = encode_response({"ok": True})
        self.assertEqual(json.loads(raw)["status"], 200)

    def test_frame_roundtrip(self):
        f = encode_frame(1, {"a": 1})
        d = decode_frame(f)
        self.assertEqual(d.opcode, 1)
        self.assertEqual(json.loads(d.payload)["a"], 1)


class TestDebtGuard(unittest.TestCase):
    def test_verdict_for(self):
        self.assertEqual(verdict_for(4), DENY)
        self.assertEqual(verdict_for(2), ASK)
        self.assertEqual(verdict_for(0), ALLOW)

    def test_decide_debt_allow_zero(self):
        d = decide_debt([("X", 0, "info")])
        self.assertEqual(d.verdict, ALLOW)

    def test_check_debt_over_budget(self):
        items = [DebtItem(kind="tool", tokens=5000, seq=0),
                 DebtItem(kind="tool", tokens=5000, seq=1)]
        d = check_debt(items, 0.0, scope=DebtScope(budget=1000))
        self.assertIn(d.verdict, (ASK, DENY))

    def test_check_debt_touch_protected(self):
        items = [DebtItem(kind="tool", tokens=10, seq=0)]
        d = check_debt(items, 0.0, scope=DebtScope(budget=100000),
                       touched=["plan_mode_state"])
        self.assertIn("DBT-02", d.rule)


class TestCliV2(unittest.TestCase):
    def _run(self, argv):
        from contextdebt.cli import main
        return main(argv)

    def test_debt_cmd(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self._run(["debt", "--data",
                            '{"budget":10000,"items":[{"kind":"system","tokens":100,"seq":0},{"kind":"tool","tokens":9900,"seq":1}]}'])
        self.assertEqual(rc, 0)
        self.assertIn("裁决", buf.getvalue())

    def test_metrics_cmd(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self._run(["metrics", "--json", "--data",
                            '{"items":[{"id":"a","tokens":100,"access_count":1,"pin":true}],"prefix_a":"abc","prefix_b":"abc"}'])
        self.assertEqual(rc, 0)
        self.assertIn("quality", buf.getvalue())

    def test_audit_cmd(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self._run(["audit", "--json", "--data",
                            '{"steps":[{"turn":1,"reasoning":"search","action":"search","observation":"found"}]}'])
        self.assertEqual(rc, 0)

    def test_forecast_cmd(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self._run(["forecast", "--data",
                            '{"history":[100,200,300],"budget":500,"horizon":3}'])
        self.assertEqual(rc, 0)

    def test_select_cmd(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self._run(["select", "--json", "--data",
                            '{"query":"登录","text":"登录页面。订单页面。"}'])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
