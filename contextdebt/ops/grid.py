"""ops.grid —— 多实例网格：把债域分片到多个节点（一致性哈希）。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _hash(key: str) -> int:
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)


@dataclass
class GridNode:
    name: str
    weight: int = 1
    capacity: int = 0
    used: int = 0

    @property
    def load(self) -> float:
        if self.capacity <= 0:
            return 0.0
        return min(1.0, self.used / self.capacity)

    def as_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "weight": self.weight,
                "capacity": self.capacity, "used": self.used,
                "load": round(self.load, 4)}


class Grid:
    """节点集合 + 一致性哈希路由。"""

    def __init__(self, nodes: Optional[List[GridNode]] = None) -> None:
        self.nodes: List[GridNode] = list(nodes or [])

    def add(self, node: GridNode) -> "Grid":
        self.nodes.append(node)
        return self

    def remove(self, name: str) -> bool:
        before = len(self.nodes)
        self.nodes = [n for n in self.nodes if n.name != name]
        return len(self.nodes) != before

    def ring(self) -> List[tuple]:
        """(hash, node) 升序；按 weight 复制虚拟节点。"""
        pts = []
        for n in self.nodes:
            for w in range(max(1, n.weight)):
                pts.append((_hash("%s#%d" % (n.name, w)), n))
        pts.sort(key=lambda x: x[0])
        return pts

    def route(self, key: str) -> Optional[GridNode]:
        if not self.nodes:
            return None
        ring = self.ring()
        h = _hash(key)
        for ph, n in ring:
            if ph >= h:
                return n
        return ring[0][1]

    def total_capacity(self) -> int:
        return sum(n.capacity for n in self.nodes)

    def total_used(self) -> int:
        return sum(n.used for n in self.nodes)

    def as_dict(self) -> Dict[str, Any]:
        return {"nodes": [n.as_dict() for n in self.nodes],
                "total_capacity": self.total_capacity(),
                "total_used": self.total_used()}


class GridRouter:
    """按「最小负载」路由（在一致哈希基础上挑负载最低的候选）。"""

    def __init__(self, grid: Grid) -> None:
        self.grid = grid

    def pick(self, key: str, candidates: int = 2) -> Optional[GridNode]:
        ring = self.grid.ring()
        if not ring:
            return None
        h = _hash(key)
        ordered = [n for ph, n in ring if ph >= h] + [n for ph, n in ring if ph < h]
        seen = []
        for n in ordered:
            if n not in seen:
                seen.append(n)
            if len(seen) >= candidates:
                break
        seen.sort(key=lambda n: (n.load, n.used))
        return seen[0] if seen else None
