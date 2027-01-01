"""语料门禁：把 corpora/*.jsonl 逐条喂给引擎，逐条核对 verdict。

语料是唯一能抓住「方向写反 / 比较整列表 / 匹配方向错」这类静默 bug
的东西 —— 单测句子照着正则写，正则多窄测试就多窄。
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from contextdebt.config import load_jsonl  # noqa: E402
from contextdebt.guard.detectors import scan_action, scan_url  # noqa: E402
from contextdebt.guard.engine import check_text, decide  # noqa: E402


def run_file(path: str) -> int:
    rows = load_jsonl(path)
    if not rows:
        print("FAIL %s: 0 条用例" % os.path.basename(path))
        return 1
    bad = 0
    for row in rows:
        want = row.get("verdict")
        rid = row.get("id", "?")
        if "text" in row:
            d = check_text(row["text"])
        elif "url" in row:
            d = decide(scan_url(row["url"]))
        elif "action" in row:
            d = decide(scan_action(row["action"]))
        else:
            print("FAIL %s: 无法识别的用例类型" % rid)
            bad += 1
            continue
        if d.verdict != want:
            print("FAIL %s want=%s got=%s rule=%s" % (rid, want, d.verdict, d.rule))
            bad += 1
    return bad, len(rows)


def main() -> int:
    d = os.path.join(ROOT, "corpora")
    files = sorted(f for f in os.listdir(d) if f.endswith(".jsonl")) if os.path.isdir(d) else []
    if not files:
        print("FAIL: corpora 扫到 0 个文件")
        return 1
    total = 0
    bad = 0
    for fn in files:
        b, n = run_file(os.path.join(d, fn))
        total += n
        bad += b
        print("  %-22s %d/%d" % (fn, n - b, n))
    if bad:
        print("FAIL %d/%d 条不符" % (bad, total))
        return 1
    print("PASS %d 个文件 / %d 条语料" % (len(files), total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
