"""技能加载：从文件 / 目录 / 字符串加载技能。

目录约定：skills/<name>/SKILL.md。目录遍历要过滤非 .md 文件，
并且 **扫描不到任何技能必须报错**（沉默失效比没有更糟）。
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

from ..contract.errors import NotFound, SpecError
from .gate import Plan, compile_skill
from .skill_compiler import compile_text


def load_plan_text(text: str, **kw) -> Plan:
    return compile_skill(text, **kw)


def load_plan_file(path: str, **kw) -> Plan:
    if not os.path.isfile(path):
        raise NotFound("技能文件不存在: %s" % path)
    with open(path, encoding="utf-8") as f:
        return compile_skill(f.read(), origin=path, **kw)


def discover(root: str) -> List[str]:
    """列出目录下所有 SKILL.md（或 *.md）。按路径排序保证确定性。"""
    if not os.path.isdir(root):
        raise NotFound("技能目录不存在: %s" % root)
    found: List[str] = []
    for dirpath, _dirs, files in os.walk(root):
        for fn in sorted(files):
            if fn.lower().endswith(".md"):
                found.append(os.path.join(dirpath, fn))
    found.sort()
    if not found:
        raise SpecError("技能目录里扫描不到任何技能: %s" % root)
    return found


def load_dir(root: str, **kw) -> List[Tuple[str, Plan]]:
    out: List[Tuple[str, Plan]] = []
    for p in discover(root):
        out.append((os.path.basename(os.path.dirname(p)) or os.path.basename(p),
                    load_plan_file(p, **kw)))
    return out


def summary(plan: Plan) -> Dict[str, object]:
    return {
        "name": plan.skill.name,
        "version": plan.skill.version,
        "steps": plan.skill.step_count,
        "actions": list(plan.skill.actions),
        "warnings": list(plan.warnings),
        "digest": plan.digest,
    }
