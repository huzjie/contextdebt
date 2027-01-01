"""选择器编译：把步骤的 selectors 编成 CompiledStep。

编译期只做静态排序与补全，不做 IO。
"""

from __future__ import annotations

from typing import List

from ..contract.models import CompiledStep, Selector, Step
from . import chain as chain_mod


def compile_step(step: Step) -> CompiledStep:
    ch = chain_mod.build(step)
    if not ch:
        return CompiledStep(step, (), False, "无选择器（不使用页面元素）")
    primary = ch[0]
    note = "主选择器 %s，备选 %d 个" % (chain_mod.fallback_key(primary), len(ch) - 1)
    return CompiledStep(step, tuple(ch), False, note)


def compile_steps(steps: List[Step]) -> List[CompiledStep]:
    return [compile_step(s) for s in steps]


def has_css_only(cstep: CompiledStep) -> bool:
    return bool(cstep.chain) and all(s.kind == "css" for s in cstep.chain)


def fragile_count(steps: List[CompiledStep]) -> int:
    """脆弱步骤计数：只有 css / nth 且没有 testid 的步骤。"""
    n = 0
    for c in steps:
        if not c.chain:
            continue
        if all(s.kind in ("css", "nth") for s in c.chain):
            n += 1
    return n
