"""口径门禁：README/project.json 里的每个数字都与实测一致。

数字是给人看的承诺，写了就得对得上。做法：
  * 实测：单测数、预设数、schema 数、语料数、ADR 数、文档数、示例数、模块数
  * 声称：README 里「N 条单测」「N 份预设」「N 篇 ADR」「N 个示例」等
  * 不一致 → FAIL

声称必须与实测一致；写错的数字比没写更糟。
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def count_tests() -> int:
    total = 0
    for d in ("tests",):
        p = os.path.join(ROOT, d)
        for fn in os.listdir(p):
            if fn.startswith("test_") and fn.endswith(".py"):
                total += len(re.findall(r"^\s*def test_", read(os.path.join(p, fn)), re.M))
    return total


def count_dir(sub: str, suffix: str) -> int:
    d = os.path.join(ROOT, sub)
    if not os.path.isdir(d):
        return 0
    return len([f for f in os.listdir(d) if f.endswith(suffix)])


def count_corpus_rows() -> int:
    d = os.path.join(ROOT, "corpora")
    n = 0
    for fn in os.listdir(d):
        if fn.endswith(".jsonl"):
            n += len([l for l in read(os.path.join(d, fn)).splitlines() if l.strip()])
    return n


def count_py_modules() -> int:
    n = 0
    for dirpath, _d, names in os.walk(os.path.join(ROOT, "contextdebt")):
        if "__pycache__" in dirpath:
            continue
        n += len([f for f in names if f.endswith(".py")])
    return n


def count_docs() -> int:
    n = 0
    for sub in ("adr", "guides", "recipes"):
        n += count_dir(os.path.join("docs", sub), ".md")
    return n


def main() -> int:
    readme = read(os.path.join(ROOT, "README.md"))
    claims: dict[str, tuple[int, str]] = {
        "tests": (count_tests(), r"(\d+)\s*条?\s*单测"),
        "presets": (count_dir("configs/presets", ".json"), r"(\d+)\s*份?\s*预设"),
        "schemas": (count_dir("schemas", ".json"), r"(\d+)\s*份?\s*schema"),
        "corpora": (count_corpus_rows(), r"(\d+)\s*条?\s*语料"),
        "adrs": (count_dir("docs/adr", ".md"), r"(\d+)\s*篇?\s*ADR"),
        "examples": (count_dir("examples", ".py"), r"(\d+)\s*个?\s*示例"),
        "modules": (count_py_modules(), r"(\d+)\s*个?\s*(?:py\s*)?模块"),
        "docs": (count_docs(), r"(\d+)\s*篇?\s*(?:文档|guide|指南)"),
    }
    bad = 0
    actual = {}
    for key, (value, rx) in claims.items():
        actual[key] = value
        found = re.findall(rx, readme)
        if not found:
            continue
        for m in found:
            if int(m) != value:
                print("FAIL 声称 %s=%s 实测=%d" % (key, m, value))
                bad += 1
    # project.json 口径
    pj = os.path.join(ROOT, "project.json")
    if os.path.isfile(pj):
        data = json.load(open(pj, encoding="utf-8"))
        for key, (value, _rx) in claims.items():
            if key in data.get("counts", {}) and int(data["counts"][key]) != value:
                print("FAIL project.json 口径 %s=%s 实测=%d" % (key, data["counts"][key], value))
                bad += 1
    if bad:
        return 1
    print("PASS 口径一致: %s" % " · ".join("%s=%d" % (k, v) for k, v in actual.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
