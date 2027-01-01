"""lower.ws —— 极简帧编解码（长度前缀 JSON，用于本地网关/单元测试）。"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from typing import Any, Dict

from ..contract.errors import ParseError


@dataclass
class Frame:
    opcode: int = 1
    payload: bytes = b""

    def as_dict(self) -> Dict[str, Any]:
        return {"opcode": self.opcode, "size": len(self.payload)}


def encode_frame(opcode: int, payload: Dict[str, Any] | bytes) -> bytes:
    if isinstance(payload, dict):
        data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    else:
        data = bytes(payload)
    return struct.pack(">BI", opcode & 0xFF, len(data)) + data


def decode_frame(data: bytes) -> Frame:
    if len(data) < 5:
        raise ParseError("帧太短: %d" % len(data))
    opcode, n = struct.unpack(">BI", data[:5])
    body = data[5:]
    if len(body) != n:
        raise ParseError("帧长度不符: 头部 %d 实际 %d" % (n, len(body)))
    return Frame(opcode=opcode, payload=body)
