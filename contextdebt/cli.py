"""contextdebt 命令行。

子命令：
  compile   编译 SKILL.md → 计划（含 digest / 警告）
  check     守卫扫描一段文本 / 一个技能文件
  run       编译 + 守卫 + 重放（memory 后端即可）
  preview   预览计划（文本 / HTML）
  doctor    自检
  version   版本
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional

from .compile.gate import compile_skill
from .compile.loader import discover, load_plan_file
from .contract.errors import LoomError
from .guard.engine import check_text
from .guard.policy import Policy, load as load_policy
from .preview import render_html, render_text
from .replay.engine import Engine, RunReport
from .report import render_json, render_md
from .backends.memory import MemoryBackend
from .ledger import Ledger

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_policy_arg(path: Optional[str]) -> Policy:
    if not path:
        return Policy()
    with open(path, encoding="utf-8") as f:
        return load_policy(json.load(f), name=os.path.basename(path))


def _cmd_compile(args: argparse.Namespace) -> int:
    plan = load_plan_file(args.file)
    if args.json:
        print(json.dumps({
            "skill": plan.skill.name, "digest": plan.digest,
            "steps": plan.skill.step_count, "warnings": plan.warnings,
        }, ensure_ascii=False, indent=2))
    else:
        print("编译 OK：%s  %d 步  digest %s" % (
            plan.skill.name, plan.skill.step_count, plan.digest[:12]))
        for w in plan.warnings:
            print("  ! %s" % w)
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            text = f.read()
    else:
        text = args.text or ""
    d = check_text(text)
    if args.json:
        print(json.dumps(d.as_dict(), ensure_ascii=False, indent=2))
    else:
        print("裁决: %s" % d.verdict)
        for r in d.reasons:
            print("  - %s" % r)
    return 0 if d.verdict == "allow" else 1


def _cmd_run(args: argparse.Namespace) -> int:
    plan = load_plan_file(args.file)
    site: Dict[str, Any] = {"pages": {}}
    if args.site:
        with open(args.site, encoding="utf-8") as f:
            site = json.load(f)
    be = MemoryBackend(site)
    led = Ledger(args.ledger) if args.ledger else Ledger()
    pol = _load_policy_arg(args.policy)
    eng = Engine(be, pol, led)
    rep = eng.run(plan, confirm=args.confirm)
    if args.format == "json":
        print(render_json.render(rep, ledger=led))
    elif args.format == "md":
        print(render_md.render(rep))
    else:
        print(render_md.render(rep))
    return 0 if rep.ok else 1


def _cmd_preview(args: argparse.Namespace) -> int:
    plan = load_plan_file(args.file)
    if args.html:
        print(render_html(plan))
    else:
        print(render_text(plan))
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    from .runtime import health
    cs = health.checks()
    ok = True
    for c in cs:
        print("%-14s %s  %s" % (c["name"], "PASS" if c["ok"] else "FAIL",
                                c["detail"]))
        ok = ok and c["ok"]
    return 0 if ok else 1


def _cmd_serve(args: argparse.Namespace) -> int:
    from .httpapi import serve
    serve(args.host, args.port)
    return 0


def _cmd_version(args: argparse.Namespace) -> int:
    from . import __version__
    print(__version__)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="contextdebt", description="浏览器自动化技能编译器")
    sub = p.add_subparsers(dest="cmd")

    c = sub.add_parser("compile")
    c.add_argument("file")
    c.add_argument("--json", action="store_true")

    k = sub.add_parser("check")
    k.add_argument("text", nargs="?")
    k.add_argument("--file", default=None)
    k.add_argument("--json", action="store_true")

    r = sub.add_parser("run")
    r.add_argument("file")
    r.add_argument("--site", default=None)
    r.add_argument("--policy", default=None)
    r.add_argument("--ledger", default=None)
    r.add_argument("--confirm", dest="confirm", action="store_true", default=None)
    r.add_argument("--format", choices=("md", "json"), default="md")

    v = sub.add_parser("preview")
    v.add_argument("file")
    v.add_argument("--html", action="store_true")

    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8080)
    s.add_argument("--host", default="127.0.0.1")

    sub.add_parser("doctor")
    sub.add_parser("version")
    from .cli_v2 import add_subcommands
    add_subcommands(sub)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 0
    try:
        if args.cmd == "compile":
            return _cmd_compile(args)
        if args.cmd == "check":
            return _cmd_check(args)
        if args.cmd == "run":
            return _cmd_run(args)
        if args.cmd == "preview":
            return _cmd_preview(args)
        if args.cmd == "doctor":
            return _cmd_doctor(args)
        if args.cmd == "serve":
            return _cmd_serve(args)
        if args.cmd == "version":
            return _cmd_version(args)
        fn = getattr(args, "func", None)
        if fn is not None:
            return fn(args)
    except LoomError as exc:
        print("错误: %s" % exc.message, file=sys.stderr)
        return 2
    ap.print_help()
    return 1
