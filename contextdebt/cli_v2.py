"""cli_v2 —— contextdebt 的 v2 子命令（debt / metrics / audit / forecast / select）。

与 cli.py 的 v1 子命令（compile / check / run / preview）并存：v2 是
「上下文债」主线的命令，v1 保留兼容。这一组命令都可以 --json 输出。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from .contract.errors import LoomError


def _load_json(arg: Optional[str]) -> Dict[str, Any]:
    if not arg:
        return {}
    try:
        if arg.startswith("@"):
            with open(arg[1:], encoding="utf-8") as f:
                return json.load(f)
        return json.loads(arg)
    except (OSError, ValueError) as exc:
        raise LoomError("参数不是合法 JSON：%s" % exc)


def _items_from(data: Dict[str, Any]) -> List[Any]:
    from .debt.model import DebtItem
    out = []
    for i, d in enumerate(data.get("items") or []):
        out.append(DebtItem(
            kind=str(d.get("kind", "note")),
            text=str(d.get("text", "")),
            tokens=int(d.get("tokens", 0)),
            id=str(d.get("id", "")),
            created_at=float(d.get("created_at", 0.0)),
            atime=float(d.get("atime", 0.0)),
            access_count=int(d.get("access_count", 0)),
            pin=bool(d.get("pin", False)),
            poison=bool(d.get("poison", False)),
            expires=float(d.get("expires", 0.0)),
            seq=int(d.get("seq", i)),
        ))
    return out


def _cmd_debt(args: argparse.Namespace) -> int:
    from .debt.model import DebtScope
    from .debt.engine import decide_compaction
    from .metrics.report import evaluate
    d = _load_json(args.data)
    items = _items_from(d)
    now = float(d.get("now", args.now or 0.0))
    scope = DebtScope(budget=int(d.get("budget", args.budget or 0)),
                      half_life=float(d.get("half_life", 0.0)))
    plan = decide_compaction(items, now, scope)
    rep = evaluate(items, prefix_a=d.get("prefix_a"), prefix_b=d.get("prefix_b"))
    out = {"verdict": plan.verdict, "reasons": list(plan.reasons),
           "evict": [i.id for i in plan.evict],
           "keep": [i.id for i in plan.keep],
           "tokens_before": plan.tokens_before,
           "tokens_after": plan.tokens_after,
           "reclaimed": plan.reclaimed,
           "metrics": rep.as_dict()}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("裁决: %s" % out["verdict"])
        for r in out["reasons"]:
            print("  - %s" % r)
        print("逐出: %s   保留: %s" % (", ".join(out["evict"]) or "-",
                                        ", ".join(out["keep"]) or "-"))
        print("回收 %d token（%d → %d），综合分 %.3f (%s)" % (
            out["reclaimed"], out["tokens_before"], out["tokens_after"],
            rep.quality.total, rep.quality.grade))
    return 0


def _cmd_metrics(args: argparse.Namespace) -> int:
    from .metrics.report import evaluate
    d = _load_json(args.data)
    rep = evaluate(d.get("items") or [],
                   prefix_a=d.get("prefix_a"), prefix_b=d.get("prefix_b"))
    if args.json:
        print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("信噪比 %.3f  有效占比 %.3f  前缀稳定 %.3f  综合 %.3f (%s)" % (
            rep.snr["snr"], rep.etu["etu"], rep.pps["pps"],
            rep.quality.total, rep.quality.grade))
        if rep.labels:
            print("标签: %s" % ", ".join(rep.labels))
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    from .reason.grader import grade_trace
    from .reason.trace import parse_trace
    d = _load_json(args.data)
    steps = parse_trace(d.get("steps") or [])
    rep = grade_trace(steps)
    if args.json:
        print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("推理链三维度：扎根 %.3f / 连贯 %.3f / 时间 %.3f → 综合 %.3f (%s)" % (
            rep.grounding.score, rep.coherence.score, rep.temporal.score,
            rep.total, rep.grade))
        for lb in rep.labels:
            print("  · %s" % lb)
    return 0


def _cmd_forecast(args: argparse.Namespace) -> int:
    from .forecast.predict import forecast_budget
    d = _load_json(args.data)
    f = forecast_budget(d.get("history") or [], int(d.get("budget", 100000)),
                        horizon=int(d.get("horizon", 10)),
                        kind=str(d.get("kind", "linear")))
    if args.json:
        print(json.dumps(f.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("预测：%s" % ("将超预算" if f.will_exceed else "不会超预算"))
        print("风险等级: %s" % f.risk)
        for p in f.points:
            print("  +%d 轮: %d tokens (%s)" % (p.turn, p.tokens, p.level))
    return 0


def _cmd_select(args: argparse.Namespace) -> int:
    from .select.run import run_selection
    d = _load_json(args.data)
    r = run_selection(str(d.get("query", "")), str(d.get("text", "")),
                      budget=int(d.get("budget", 2000)),
                      top_k=int(d.get("top_k", 6)),
                      lambda_mmr=float(d.get("lambda_mmr", 0.7)))
    if args.json:
        print(json.dumps(r.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("切块 %d 条，选中 %d 条" % (len(r.chunks), len(r.selected)))
        for s in r.selected:
            print("  %.3f %s" % (s.score, str(getattr(s.item, "text", ""))[:50]))
    return 0


def _cmd_evolve(args: argparse.Namespace) -> int:
    """时钟/演化：把一串历史 token 推演成债表演化，统计超预算轮次。"""
    from .debt.model import DebtItem, DebtScope
    from .debt.engine import DebtEngine
    from .debt.store import DebtStore
    d = _load_json(args.data)
    history = [int(x) for x in (d.get("history") or [])]
    budget = int(d.get("budget", 100000))
    store = DebtStore()
    eng = DebtEngine(DebtScope(budget=budget,
                               max_evict_ratio=float(d.get("max_evict_ratio", 1.0))))
    over = 0
    for i, tok in enumerate(history):
        for rep in range(int(d.get("chatto", 1))):
            it = DebtItem(kind="assistant" if rep else "user",
                          text="turn %d" % i, tokens=tok // max(1, int(d.get("chatto", 1))),
                          seq=len(store._ops), created_at=float(i),
                          atime=float(i), access_count=1 if rep else 0)
            store.put(it)
        plan = eng.plan(store.live(), float(i))
        if plan.verdict not in ("allow",):
            over += 1
            for e in plan.evict:
                store.evict(e.id)
    out = {"turns": len(history), "over_budget_turns": over,
           "final_tokens": store.total_tokens(),
           "stats": store.stats()}
    print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def add_subcommands(sub) -> None:
    dn = sub.add_parser("debt", help="上下文债裁决")
    dn.add_argument("--data", default=None)
    dn.add_argument("--now", type=float, default=0.0)
    dn.add_argument("--budget", type=int, default=0)
    dn.add_argument("--json", action="store_true")
    dn.set_defaults(func=_cmd_debt)

    mn = sub.add_parser("metrics", help="上下文健康度指标")
    mn.add_argument("--data", default=None)
    mn.add_argument("--json", action="store_true")
    mn.set_defaults(func=_cmd_metrics)

    au = sub.add_parser("audit", help="推理链三维审计")
    au.add_argument("--data", default=None)
    au.add_argument("--json", action="store_true")
    au.set_defaults(func=_cmd_audit)

    fc = sub.add_parser("forecast", help="预算预测")
    fc.add_argument("--data", default=None)
    fc.add_argument("--json", action="store_true")
    fc.set_defaults(func=_cmd_forecast)

    se = sub.add_parser("select", help="相关性选择")
    se.add_argument("--data", default=None)
    se.add_argument("--json", action="store_true")
    se.set_defaults(func=_cmd_select)

    ev = sub.add_parser("evolve", help="债表演化模拟")
    ev.add_argument("--data", default=None)
    ev.set_defaults(func=_cmd_evolve)
