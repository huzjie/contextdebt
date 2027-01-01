"""选择器解析与编译。

一条选择器可以是：
    css:#submit
    role:button[name=提交]
    label:用户名
    text:登录
    testid:login-submit
    nth:3

解析成 Selector 对象；空值与非法的 kind 直接报错 —— 不静默丢弃。
"""

from __future__ import annotations

from typing import List

from ..contract.errors import ParseError
from ..contract.models import SELECTOR_KINDS, Selector

DEFAULT_PRIORITY = {
    "testid": 90,
    "role": 70,
    "label": 60,
    "css": 50,
    "text": 40,
    "nth": 10,
}


def parse_one(text: str) -> Selector:
    s = (text or "").strip()
    if not s:
        raise ParseError("空选择器")
    if ":" not in s:
        # 裸露的 css 选择器
        return Selector("css", s, DEFAULT_PRIORITY["css"])
    kind, _, value = s.partition(":")
    kind = kind.strip().lower()
    value = value.strip()
    if kind not in SELECTOR_KINDS:
        raise ParseError("未知选择器类型: %s" % kind)
    if not value:
        raise ParseError("选择器缺值: %s" % s)
    name = ""
    if kind in ("role", "label", "text") and "[" in value and value.endswith("]"):
        base, _, attrs = value.partition("[")
        value = base.strip()
        attrs = attrs[:-1]
        name = attrs.strip()
    return Selector(kind, value, DEFAULT_PRIORITY[kind], name)


def parse_many(texts: List[str]) -> List[Selector]:
    return [parse_one(t) for t in texts or []]


def order(selectors: List[Selector]) -> List[Selector]:
    """按优先级降序、同分按 (kind, value) 升序，保证确定性。"""
    return sorted(selectors, key=lambda s: (-s.priority, s.kind, s.value))
