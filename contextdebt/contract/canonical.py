"""规范化 JSON 与内容摘要。

> canonical digest 是「顺序无关」的：键排序、紧凑分隔、非 ASCII 保留。
> 同一份语义相同的对象必须算出同一个 digest —— 账本、基线回归、幂等缓存
> 全部依赖这一点。少一个参数就会让同一技能算出两个 digest。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping

VERSION = "1"


def dumps(obj: Any) -> str:
    return json.dumps(
        obj,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def canonical_bytes(obj: Any) -> bytes:
    return dumps(obj).encode("utf-8")


def digest(obj: Any, *, salt: str = "") -> str:
    h = hashlib.sha256()
    if salt:
        h.update(salt.encode("utf-8"))
    h.update(canonical_bytes(obj))
    return h.hexdigest()


def short_digest(obj: Any, n: int = 16) -> str:
    return digest(obj)[:n]


def digest_parts(*parts: Iterable[str]) -> str:
    """把若干字符串按「长度前缀」方式串起来再哈希。

    直接 join 会让 ("a","bc") 和 ("ab","c") 撞同一个摘要 —— 长度前缀是
    防不掉的。同理，跨平台时路径分隔符必须统一成 "/" 再参与摘要。
    """
    h = hashlib.sha256()
    for p in parts:
        b = p.encode("utf-8")
        h.update(b"%d:" % len(b))
        h.update(b)
        h.update(b"|")
    return h.hexdigest()


def normalize_value(value: Any) -> Any:
    """把值归一化成可稳定序列化的形态。"""
    if isinstance(value, Mapping):
        return {str(k): normalize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [normalize_value(v) for v in value]
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value
