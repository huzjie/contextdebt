"""SKILL.md 读取：frontmatter + 正文。

正文（Markdown）本身也能声明步骤 —— 用 fenced code block 写 JSON 数组，
这样技能文档与可执行步骤是同一个文件，不会漂移。
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

from ..contract.errors import ParseError
from . import schema

_FENCE = re.compile(r"```(?:json|jsonc)?\s*\n(.*?)```", re.DOTALL)


def load_text(text: str) -> Tuple[Dict[str, Any], str]:
    meta, body = schema.split_frontmatter(text)
    if not isinstance(meta, dict):
        raise ParseError("frontmatter 必须是 mapping")
    return meta, body


def steps_from_body(body: str) -> List[Dict[str, Any]]:
    """从正文里找第一个 JSON 代码块，解析为步骤数组。

    只认第一个「看起来像步骤表」的块，避免把示例代码误当步骤。
    """
    for m in _FENCE.finditer(body or ""):
        raw = m.group(1).strip()
        if not raw.startswith("["):
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(data, list) and all(isinstance(x, dict) for x in data):
            return data
    return []


def load(text: str) -> Tuple[Dict[str, Any], str, List[Dict[str, Any]]]:
    meta, body = load_text(text)
    steps = steps_from_body(body)
    inline = meta.get("steps")
    if isinstance(inline, list) and inline and not steps:
        steps = [s for s in inline if isinstance(s, dict)]
    return meta, body, steps
