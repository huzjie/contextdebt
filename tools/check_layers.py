"""分层单向依赖门禁。

    0 contract → 1 lex → 2 selectors → 3 ledger → 4 guard → 5 compile
      → 6 backends → 7 replay → 8 approve → 9 choose → 10 explain
      → 11 preview → 12 report → 13 httpapi → 14 sdk → 15 runtime
      → 16 cli

evals 是旁路层（只被 cli 允许引用）。任何「从低层 import 高层」直接 FAIL。
扫到 0 条 import 必须 FAIL（沉默失效）。
"""

from __future__ import annotations

import ast
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "contextdebt")

RANKS = {
    "contract": 0,
    "lex": 1,
    "selectors": 2,
    "ledger": 3,
    "guard": 4,
    "compile": 5,
    "backends": 6,
    "replay": 7,
    "approve": 8,
    "choose": 9,
    "explain": 10,
    "preview": 11,
    "report": 12,
    "httpapi": 13,
    "sdk": 14,
    "runtime": 15,
    "cli": 16,
    "evals": 99,
}

BYPASS = {"cli": {"evals"}}
TOP_LEVEL = {"cli": 16, "__init__": None, "__main__": None}


def layer_of(path: str) -> int:
    rel = os.path.relpath(path, PKG).replace("\\", "/")
    parts = rel.split("/")
    if len(parts) == 1:
        name = parts[0][:-3] if parts[0].endswith(".py") else parts[0]
        if name == "__main__":
            return 17  # 入口脚本，允许引用 cli
        if name == "__init__":
            return 0
        v = TOP_LEVEL.get(name, 16)
        return 0 if v is None else v
    return RANKS.get(parts[0], 0)


def raw_imports(path: str):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                # 相对导入：解析成绝对模块路径
                pkg_parts = os.path.relpath(path, PKG).replace("\\", "/").split("/")[:-1]
                base = pkg_parts[: len(pkg_parts) - (node.level - 1)] if node.level > 1 else pkg_parts
                if node.module:
                    base = base + node.module.split(".")
                yield node.lineno, ".".join(base)
            elif node.module and node.module.startswith("contextdebt."):
                yield node.lineno, node.module[len("contextdebt."):]


def main() -> int:
    count = 0
    files = 0
    bad = []
    for dirpath, _dirs, names in os.walk(PKG):
        if "__pycache__" in dirpath:
            continue
        for fn in sorted(names):
            if not fn.endswith(".py"):
                continue
            files += 1
            p = os.path.join(dirpath, fn)
            cur_layer = layer_of(p)
            cur_name = os.path.relpath(p, PKG).replace("\\", "/").split("/")[0]
            for lineno, target in raw_imports(p):
                count += 1
                tgt_name = target.split(".")[0]
                if not tgt_name:
                    continue
                tgt_layer = RANKS.get(tgt_name, 0)
                if tgt_name in BYPASS.get(cur_name, set()):
                    continue
                if tgt_name == "evals" and cur_name != "cli":
                    bad.append((os.path.relpath(p, ROOT), lineno, target, "evals 只允许 cli 引用"))
                    continue
                if tgt_layer > cur_layer:
                    bad.append((os.path.relpath(p, ROOT), lineno, target,
                                "层号倒流 %d → %d" % (cur_layer, tgt_layer)))
    if files == 0 or count == 0:
        print("FAIL: 扫到 0 个文件或 0 条 import（检查器可能失效）")
        return 1
    if bad:
        for p, n, t, why in bad:
            print("FAIL %s:%d -> %s（%s）" % (p, n, t, why))
        return 1
    print("PASS 分层单向：%d 个文件 / %d 条 import" % (files, count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
