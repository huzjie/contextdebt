"""select.run —— 选择流程编排（查询 → 切块 → 打分 → 装配 → 报告）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .budget import Packed, pack_with_budget
from .chunker import chunk_text
from .selector import Selected, select_items


@dataclass
class SelectionRun:
    query: str
    chunks: List[Any] = field(default_factory=list)
    selected: List[Selected] = field(default_factory=list)
    packed: Optional[Packed] = None

    def as_dict(self) -> Dict[str, Any]:
        return {"query": self.query, "chunks": len(self.chunks),
                "selected": [s.as_dict() for s in self.selected],
                "packed": self.packed.as_dict() if self.packed else None}


def run_selection(query: str, text: str, *, budget: int = 2000,
                  top_k: int = 6, lambda_mmr: float = 0.7) -> SelectionRun:
    chunks = chunk_text(text)
    sel = select_items(query, chunks, top_k, lambda_mmr=lambda_mmr) if chunks else []
    if sel:
        packed = pack_with_budget([s.item for s in sel], budget)
    else:
        packed = Packed(budget=budget)
    return SelectionRun(query=query, chunks=chunks, selected=sel, packed=packed)
