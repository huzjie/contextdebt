"""能力清单解析：技能声明自己「会做什么 / 需要什么」。

能力串的两种写法都要认，这是防「配置写了但没生效」类 bug 的关键：

    browser:click               资源前缀式
    click:browser               动词前缀式
    net:read:*.example.com      带作用域
"""

from __future__ import annotations

from typing import List, Tuple

from ..contract.errors import ParseError

_VERBS = ("read", "write", "click", "press", "fill", "goto", "eval", "download", "upload")


def parse(cap: str) -> Tuple[str, str, str]:
    """返回 (kind, verb, target)。

    kind 是资源类（browser 等），verb 是动作词，target 是作用域。
    """
    parts = [p for p in (cap or "").strip().split(":") if p != ""]
    if not parts:
        raise ParseError("空能力串")
    if len(parts) == 1:
        return parts[0], "*", "*"
    # 两种写法都要认，但只有「第二个词是动词」时才把第一个当动词 ——
    # 「browser:click:...」里 click 是动词（资源在前），
    # 「click:browser:...」里 browser 不是动词（动词在前）。
    # 原先反过来写，导致 browser:click 被解析成 (click, browser)，
    # covers 全错且不报错。
    if parts[0] in _VERBS and parts[1] not in _VERBS:
        # 动词前缀式：click:browser:scope
        return parts[1], parts[0], ":".join(parts[2:]) or "*"
    # 资源前缀式：browser:click:scope
    return parts[0], parts[1], ":".join(parts[2:]) or "*"


def parse_all(caps: List[str]) -> List[Tuple[str, str, str]]:
    return [parse(c) for c in caps or []]


def covers(parent: str, child: str) -> bool:
    """parent 是否覆盖 child（同 kind + 同 verb + 作用域通配）。"""
    pk, pv, pt = parse(parent)
    ck, cv, ct = parse(child)
    if pk != ck or pv != cv:
        return False
    if pt in ("*", "**"):
        return True
    if pt == ct:
        return True
    if pt.startswith("*.") and (ct == pt[2:] or ct.endswith(pt[1:])):
        return True
    if pt.endswith(".**") and ct.startswith(pt[:-2]):
        return True
    return False
