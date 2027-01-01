"""零第三方依赖门禁：AST 扫描所有 import，白名单以外一律 FAIL。

扫到 0 个 import 必须 FAIL —— 沉默失效的检查器比没有更糟。
"""

from __future__ import annotations

import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "contextdebt")

STDLIB = set(getattr(sys, "stdlib_module_names", ()))
THIRD_PARTY_ALLOW = {
    "playwright",  # 可选依赖，仅在 PlaywrightBackend.__init__ 里延迟导入
}


def scan(path: str):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield node.lineno, a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue  # 相对导入
            if node.module:
                yield node.lineno, node.module.split(".")[0]


def main() -> int:
    files = 0
    imports = 0
    bad = []
    for dirpath, _dirs, names in os.walk(PKG):
        if "__pycache__" in dirpath:
            continue
        for fn in sorted(names):
            if not fn.endswith(".py"):
                continue
            files += 1
            p = os.path.join(dirpath, fn)
            for lineno, mod in scan(p):
                imports += 1
                if mod in STDLIB or mod == "contextdebt" or mod in THIRD_PARTY_ALLOW:
                    continue
                bad.append((os.path.relpath(p, ROOT), lineno, mod))
    if files == 0 or imports == 0:
        print("FAIL: 扫到 0 个文件或 0 条 import（检查器可能失效）")
        return 1
    if bad:
        for p, n, m in bad:
            print("FAIL 第三方依赖: %s:%d -> %s" % (p, n, m))
        return 1
    print("PASS 零依赖：%d 个文件 / %d 条 import" % (files, imports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
