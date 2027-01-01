"""一键全量验证：编译检查 / 单测 / 门禁 / 示例。"""

from __future__ import annotations

import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args, timeout=600):
    t0 = time.time()
    r = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True,
                       text=True, timeout=timeout)
    return r.returncode == 0, time.time() - t0, (r.stdout + r.stderr)


def main() -> int:
    fast = "--fast" in sys.argv
    steps = [
        ("compileall", ["-m", "compileall", "-q", "contextdebt"]),
        ("单元测试", ["-m", "unittest", "discover", "-s", "tests", "-q"]),
        ("健康检查", ["tools/healthcheck.py"]),
        ("示例", ["scripts/run_examples.py"]),
    ]
    if fast:
        steps = [s for s in steps if s[0] in ("单元测试", "健康检查")]
    bad = 0
    t0 = time.time()
    for name, args in steps:
        ok, dur, out = run(args)
        print("%-10s %s %6.1fs" % (name, "PASS" if ok else "FAIL", dur))
        if not ok:
            bad += 1
            print((out or "")[-1500:])
    total = time.time() - t0
    if bad:
        print("verify_all: %d/%d FAIL (%.1fs)" % (bad, len(steps), total))
        return 1
    print("verify_all: ALL PASS (%d 项, %.1fs)" % (len(steps), total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
