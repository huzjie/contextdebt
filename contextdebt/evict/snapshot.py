"""evict.snapshot —— 压缩前快照（可回滚）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..contract.canonical import digest as _digest


@dataclass
class Snapshot:
    version: int
    created_at: float
    items: List[Dict[str, Any]] = field(default_factory=list)
    digest: str = ""
    meta: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def capture(cls, store, version: Optional[int] = None, now: float = 0.0) -> "Snapshot":
        st = store.state(version)
        items = [st[k].as_dict() if hasattr(st[k], "as_dict") else dict(st[k]) for k in sorted(st, key=lambda x: st[x].seq)]
        return cls(version=(len(store._ops) if version is None else version),
                   created_at=now, items=items,
                   digest=_digest(items), meta={"count": len(items)})

    def as_dict(self) -> Dict[str, Any]:
        return {"version": self.version, "created_at": self.created_at,
                "digest": self.digest, "count": len(self.items),
                "items": self.items, "meta": dict(self.meta)}


class SnapshotStore:
    """保存一串快照，支持「回到任一版本」。"""

    def __init__(self) -> None:
        self._snaps: List[Snapshot] = []

    def take(self, store, now: float = 0.0, label: str = "") -> Snapshot:
        s = Snapshot.capture(store, now=now)
        if label:
            s.meta["label"] = label
        self._snaps.append(s)
        return s

    def __len__(self) -> int:
        return len(self._snaps)

    def all(self) -> List[Snapshot]:
        return list(self._snaps)

    def latest(self) -> Optional[Snapshot]:
        return self._snaps[-1] if self._snaps else None

    def by_label(self, label: str) -> Optional[Snapshot]:
        for s in reversed(self._snaps):
            if s.meta.get("label") == label:
                return s
        return None

    def get(self, version: int) -> Optional[Snapshot]:
        for s in self._snaps:
            if s.version == version:
                return s
        return None

    def clear(self) -> None:
        self._snaps.clear()
