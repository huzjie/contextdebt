"""ops.rotate —— 日志轮转（按大小切分 jsonl，保留最近 N 个）。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class Rotated:
    files: List[str] = field(default_factory=list)
    dropped: int = 0
    lines: int = 0

    def as_dict(self) -> Dict[str, Any]:
        return {"files": list(self.files), "dropped": self.dropped,
                "lines": self.lines}


def rotation_plan(path: str, max_bytes: int = 4 << 20,
                  keep: int = 5) -> Dict[str, Any]:
    """给定文件大小，返回是否该轮转以及轮转后保留哪些文件。"""
    if not os.path.isfile(path):
        return {"exists": False, "rotate": False, "size": 0, "keep": keep}
    size = os.path.getsize(path)
    return {"exists": True, "rotate": size > max_bytes, "size": size,
            "keep": keep, "max_bytes": max_bytes}


def rotate_jsonl(path: str, max_bytes: int = 4 << 20,
                 keep: int = 5) -> Rotated:
    """超限就把当前文件改名 .1 并新建空文件；返回轮转结果。"""
    plan = rotation_plan(path, max_bytes, keep)
    if not plan.get("exists") or not plan.get("rotate"):
        return Rotated(files=[path] if plan.get("exists") else [],
                       lines=_count_lines(path) if plan.get("exists") else 0)
    # 依次后移
    for i in range(keep - 1, 0, -1):
        src = "%s.%d" % (path, i)
        dst = "%s.%d" % (path, i + 1)
        if os.path.isfile(src):
            os.replace(src, dst)
    os.replace(path, path + ".1")
    with open(path, "w", encoding="utf-8") as f:
        f.write("")
    files = [path] + ["%s.%d" % (path, i) for i in range(1, keep + 1)]
    files = [f for f in files if os.path.isfile(f)]
    return Rotated(files=files, dropped=0, lines=0)


def _count_lines(path: str) -> int:
    try:
        with open(path, encoding="utf-8") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0
