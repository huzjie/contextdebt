"""debt.store —— 上下文债的持久化（time-travel 审计）。

存储形态：append-only 的「操作日志」（ops.jsonl）。每一条 op 都是
「记一笔债 / 访问一次 / 改写状态 / 逐出」——读回时重放操作日志，
得到某个版本（时间点）的债表。这就是审计意义上的 time-travel：
即使内存里已经是压缩后的状态，也能回放看到「当时长什么样」。

为什么不用快照：快照每写一次 O(N)，而且丢了「怎么变成这样」。
操作日志同时回答「现在是什么」和「怎么走到这里」。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from ..contract.errors import NotFound
from .model import DebtItem, KINDS


class DebtStore:
    """基于操作日志的债表存储。"""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path
        self._ops: List[Dict[str, Any]] = []
        if path and os.path.isfile(path):
            self._load()

    # ---- 写 ----

    def append(self, op: str, **payload: Any) -> Dict[str, Any]:
        rec = {"op": op, "version": len(self._ops)}
        rec.update(payload)
        self._ops.append(rec)
        self._persist()
        return rec

    def put(self, item: DebtItem) -> int:
        return self.append("put", item=item.as_dict())["version"]

    def touch(self, item_id: str, now: float) -> Optional[int]:
        it = self._find(item_id)
        if it is None:
            return None
        return self.append("touch", id=item_id, atime=now)["version"]

    def set_pin(self, item_id: str, pin: bool) -> Optional[int]:
        if self._find(item_id) is None:
            return None
        return self.append("pin", id=item_id, pin=bool(pin))["version"]

    def evict(self, item_id: str) -> Optional[int]:
        if self._find(item_id) is None:
            return None
        return self.append("evict", id=item_id)["version"]

    def revive(self, item_id: str) -> Optional[int]:
        if self._find(item_id) is None:
            return None
        return self.append("revive", id=item_id)["version"]

    # ---- 读 ----

    def version(self) -> int:
        return len(self._ops)

    def _load(self) -> None:
        if not self.path or not os.path.isfile(self.path):
            self._ops = []
            return
        out: List[Dict[str, Any]] = []
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        self._ops = out

    def _persist(self) -> None:
        if not self.path:
            return
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for r in self._ops:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, self.path)

    def _find(self, item_id: str) -> Optional[DebtItem]:
        return self.state().get(item_id)

    def state(self, version: Optional[int] = None) -> Dict[str, DebtItem]:
        """重放到 version 版本（None=最新），返回 {id: DebtItem}。"""
        upto = len(self._ops) if version is None else max(0, min(version, len(self._ops)))
        items: Dict[str, DebtItem] = {}
        for rec in self._ops[:upto]:
            op = rec.get("op")
            if op == "put":
                d = rec.get("item") or {}
                try:
                    it = DebtItem(
                        kind=str(d.get("kind", "note")),
                        text=str(d.get("text", "")),
                        tokens=int(d.get("tokens", 0)),
                        id=str(d.get("id", "")),
                        created_at=float(d.get("created_at", 0.0)),
                        atime=float(d.get("atime", 0.0)),
                        access_count=int(d.get("access_count", 0)),
                        pin=bool(d.get("pin", False)),
                        poison=bool(d.get("poison", False)),
                        expires=float(d.get("expires", 0.0)),
                        seq=int(d.get("seq", 0)),
                        meta=dict(d.get("meta") or {}),
                    )
                except (ValueError, TypeError):
                    continue
                items[it.id] = it
            elif op == "touch":
                it = items.get(str(rec.get("id", "")))
                if it is not None:
                    it.atime = float(rec.get("atime", it.atime))
                    it.access_count += 1
            elif op == "pin":
                it = items.get(str(rec.get("id", "")))
                if it is not None:
                    it.pin = bool(rec.get("pin", True))
            elif op == "evict":
                it = items.get(str(rec.get("id", "")))
                if it is not None:
                    it.meta["evicted"] = True
            elif op == "revive":
                it = items.get(str(rec.get("id", "")))
                if it is not None:
                    it.meta.pop("evicted", None)
        return items

    def live(self, version: Optional[int] = None) -> List[DebtItem]:
        """未被逐出的条目（按 seq 排序）。"""
        st = self.state(version)
        return sorted((it for it in st.values() if not it.meta.get("evicted")),
                      key=lambda i: i.seq)

    def total_tokens(self, version: Optional[int] = None) -> int:
        return sum(it.tokens for it in self.live(version))

    def history(self, item_id: str) -> List[Dict[str, Any]]:
        """某条债的全部操作史（审计用）。"""
        return [r for r in self._ops if str(r.get("id", "")) == item_id
                or (r.get("op") == "put" and (r.get("item") or {}).get("id") == item_id)]

    def diff(self, v1: int, v2: int) -> Dict[str, Any]:
        """两个版本之间的差异：新增 / 消失 / 被逐出 / 恢复。"""
        a, b = self.state(v1), self.state(v2)
        added = [i for i in b if i not in a]
        removed = [i for i in a if i not in b]
        evicted = [i for i in b if i in a and b[i].meta.get("evicted")
                   and not a[i].meta.get("evicted")]
        revived = [i for i in b if i in a and not b[i].meta.get("evicted")
                   and a[i].meta.get("evicted")]
        return {"added": added, "removed": removed,
                "evicted": evicted, "revived": revived}

    # ---- 诊断 ----

    def stats(self) -> Dict[str, Any]:
        st = self.state()
        live = [i for i in st.values() if not i.meta.get("evicted")]
        return {
            "ops": len(self._ops),
            "items": len(st),
            "live": len(live),
            "tokens": sum(i.tokens for i in live),
            "pinned": sum(1 for i in live if i.pin),
            "poison": sum(1 for i in live if i.poison),
        }
