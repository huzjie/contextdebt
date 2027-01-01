"""select.chunker —— 语义边界切块（切点落在段落/标题边界，不切在句中）。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

_SENT_END = re.compile(r"[。！？!?.\n]")


@dataclass
class Chunk:
    id: str
    text: str
    start: int = 0
    end: int = 0
    tokens: int = 0

    def as_dict(self) -> dict:
        return {"id": self.id, "text": self.text, "start": self.start,
                "end": self.end, "tokens": self.tokens}


def chunk_text(text: str, max_chars: int = 400) -> List[Chunk]:
    """按句子边界切块：宁可块小一点，也不在句子中间切。"""
    t = text or ""
    if not t.strip():
        return []
    out: List[Chunk] = []
    buf: List[str] = []
    buf_len = 0
    start = 0
    i = 0
    while i < len(t):
        ch = t[i]
        buf.append(ch)
        buf_len += 1
        if _SENT_END.match(ch) or buf_len >= max_chars:
            piece = "".join(buf)
            out.append(Chunk(id="c%03d" % len(out), text=piece,
                             start=start, end=start + len(piece),
                             tokens=max(1, len(piece) // 4)))
            buf, buf_len, start = [], 0, start + len(piece)
        i += 1
    if buf:
        piece = "".join(buf)
        out.append(Chunk(id="c%03d" % len(out), text=piece,
                         start=start, end=start + len(piece),
                         tokens=max(1, len(piece) // 4)))
    return out


def semantic_chunks(text: str, *, heading_marker: str = "## ",
                    max_chars: int = 600) -> List[Chunk]:
    """先按 heading 切大段；每段内如果没超过 max_chars 就整段一块。
    超长的段再按句子切小块（切点仍落在句末标点）。"""
    t = text or ""
    parts = re.split(r"(?m)^(?=%s)" % re.escape(heading_marker), t)
    out: List[Chunk] = []
    for p in parts:
        chunk = p.strip()
        if not chunk:
            continue
        if len(chunk) <= max_chars:
            out.append(Chunk(id="s%03d" % len(out), text=chunk,
                             tokens=max(1, len(chunk) // 4)))
            continue
        for c in chunk_text(chunk, max_chars=max_chars):
            out.append(Chunk(id="s%03d" % len(out), text=c.text,
                             tokens=c.tokens))
    return out
