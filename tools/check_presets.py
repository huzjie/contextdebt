"""配置预设门禁：每份预设都能加载、名字与文件名一致、键在白名单内。"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from contextdebt.config import list_presets, load_preset  # noqa: E402
from contextdebt.contract.errors import ConfigError  # noqa: E402


def main() -> int:
    names = list_presets(ROOT)
    if not names:
        print("FAIL: 一份预设都没扫到")
        return 1
    bad = 0
    for n in names:
        try:
            p = load_preset(ROOT, n)
        except ConfigError as exc:
            print("FAIL %s: %s" % (n, exc))
            bad += 1
            continue
        if p.name != n:
            print("FAIL %s: name=%s 与文件名不一致" % (n, p.name))
            bad += 1
        if p.max_steps <= 0 or p.max_tokens <= 0:
            print("FAIL %s: 预算非法" % n)
            bad += 1
        if not p.allow_schemes:
            print("FAIL %s: allow_schemes 为空" % n)
            bad += 1
    if bad:
        return 1
    print("PASS %d 份预设" % len(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
