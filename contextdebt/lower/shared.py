"""lower.shared —— 线格式的请求/响应编解码（契约即数据）。"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from ..contract.errors import ParseError


class WireError(ParseError):
    """线格式错误。"""


def decode_request(body: bytes) -> Dict[str, Any]:
    """把 HTTP body 解成请求 dict；非法 JSON / 非对象 → WireError。"""
    if not body:
        return {}
    try:
        d = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise WireError("请求体不是合法 JSON: %s" % exc)
    if not isinstance(d, dict):
        raise WireError("请求体必须是 JSON 对象")
    return d


def encode_response(payload: Dict[str, Any], status: int = 200) -> bytes:
    """把响应 dict 编成 UTF-8 JSON bytes。"""
    if not isinstance(payload, dict):
        payload = {"data": payload}
    out = dict(payload)
    out.setdefault("status", status)
    return json.dumps(out, ensure_ascii=False, sort_keys=True).encode("utf-8")
