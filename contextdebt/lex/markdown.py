"""极简 Markdown 扫描：标题、代码块、链接。

只做「可复现的文本分析」，不渲染 HTML（渲染在 report 层做，且必须转义）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FENCE = re.compile(r"^```")


@dataclass
class Heading:
    level: int
    text: str
    line: int


@dataclass
class Scan:
    headings: List[Heading] = field(default_factory=list)
    fenced_blocks: int = 0
    lines: List[str] = field(default_factory=list)


def scan(text: str) -> Scan:
    out = Scan(lines=text.splitlines())
    in_code = False
    for i, line in enumerate(out.lines):
        if _FENCE.match(line.strip()):
            if in_code:
                in_code = False
            else:
                in_code = True
                out.fenced_blocks += 1
            continue
        if in_code:
            continue
        m = _HEADING.match(line)
        if m:
            out.headings.append(Heading(len(m.group(1)), m.group(2), i + 1))
    return out


def heading_of(text: str, level: int = 1) -> str:
    for h in scan(text).headings:
        if h.level == level:
            return h.text
    return ""


def title_key(text: str) -> str:
    """标题归一化成 id 片段：小写、空白转 -、去掉标点。"""
    t = heading_of(text).strip().lower()
    t = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "-", t).strip("-")
    return t
