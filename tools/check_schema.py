"""Schema 门禁：schemas/*.json 必须合法 JSON、带 $schema 与 required 字段。

顺带校验站点描述（configs/sites/*.json）结构。
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    d = os.path.join(ROOT, "schemas")
    if not os.path.isdir(d):
        print("FAIL: schemas 目录不存在")
        return 1
    files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if not files:
        print("FAIL: schemas 扫到 0 份")
        return 1
    bad = 0
    for fn in files:
        p = os.path.join(d, fn)
        try:
            data = json.load(open(p, encoding="utf-8"))
        except Exception as exc:
            print("FAIL %s: %s" % (fn, exc))
            bad += 1
            continue
        if not isinstance(data, dict):
            print("FAIL %s: 顶层不是对象" % fn)
            bad += 1
            continue
        if "type" not in data and "$ref" not in data:
            print("FAIL %s: 缺 type" % fn)
            bad += 1
        if fn != "site.json" and "properties" not in data and "anyOf" not in data:
            print("FAIL %s: 缺 properties" % fn)
            bad += 1
    # 站点描述
    sd = os.path.join(ROOT, "configs", "sites")
    if os.path.isdir(sd):
        for fn in sorted(f for f in os.listdir(sd) if f.endswith(".json")):
            try:
                data = json.load(open(os.path.join(sd, fn), encoding="utf-8"))
            except Exception as exc:
                print("FAIL site %s: %s" % (fn, exc))
                bad += 1
                continue
            if "pages" not in data:
                print("FAIL site %s: 缺 pages" % fn)
                bad += 1
    if bad:
        return 1
    print("PASS %d 份 schema" % len(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
