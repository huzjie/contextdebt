"""文档门禁：README / docs 的结构完整性。

检查项：
  * README 存在且含必需章节
  * docs/adr 存在且每篇有标题
  * docs/guides / docs/recipes 非空
  * 每个 docs 文件有 H1
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED_README = ["# contextdebt", "## 快速开始", "## 架构", "## 可复用要点", "## 踩坑"]

H1 = re.compile(r"^#\s+(.+)$", re.M)


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def main() -> int:
    bad: list[str] = []
    readme = os.path.join(ROOT, "README.md")
    if not os.path.isfile(readme):
        print("FAIL: 缺 README.md")
        return 1
    text = read(readme)
    for sec in REQUIRED_README:
        if sec not in text:
            bad.append("README 缺章节: %s" % sec)
    for sub in ("adr", "guides", "recipes"):
        d = os.path.join(ROOT, "docs", sub)
        if not os.path.isdir(d):
            bad.append("缺 docs/%s" % sub)
            continue
        files = sorted(f for f in os.listdir(d) if f.endswith(".md"))
        if not files:
            bad.append("docs/%s 为空" % sub)
            continue
        for fn in files:
            t = read(os.path.join(d, fn))
            if not H1.search(t):
                bad.append("docs/%s/%s 缺 H1" % (sub, fn))
    if bad:
        for b in bad:
            print("FAIL", b)
        return 1
    print("PASS README + docs 结构完整")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
