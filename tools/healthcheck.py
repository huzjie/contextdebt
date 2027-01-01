"""一键健康检查：汇总所有门禁的结果。"""

from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GATES = [
    "tools/check_deps.py",
    "tools/check_layers.py",
    "tools/check_presets.py",
    "tools/check_schema.py",
    "tools/check_corpus.py",
    "tools/check_docs.py",
    "tools/check_claims.py",
    "tools/check_pipeline.py",
    "tools/check_cli.py",
]


def main() -> int:
    bad = 0
    rows = []
    for g in GATES:
        p = os.path.join(ROOT, g)
        if not os.path.isfile(p):
            print("FAIL %s: 文件不存在" % g)
            bad += 1
            continue
        r = subprocess.run([sys.executable, p], cwd=ROOT, capture_output=True,
                           text=True, timeout=180)
        ok = r.returncode == 0
        tail = (r.stdout.strip().splitlines() or [""])[-1][:90]
        rows.append((os.path.basename(g), ok, tail))
        if not ok:
            bad += 1
            print("FAIL %s\n%s" % (g, (r.stdout + r.stderr)[-800:]))
        else:
            print("PASS %-22s %s" % (os.path.basename(g), tail))
    if bad:
        print("健康检查: %d/%d 通过" % (len(rows) - bad, len(rows)))
        return 1
    print("健康检查: %d/%d 全部通过" % (len(rows), len(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
