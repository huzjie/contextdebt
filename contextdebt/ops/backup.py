"""ops.backup —— 账本备份与恢复（内容寻址 + digest 校验）。"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class BackupResult:
    ok: bool = False
    path: str = ""
    digest: str = ""
    size: int = 0
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"ok": self.ok, "path": self.path, "digest": self.digest,
                "size": self.size, "detail": self.detail}


@dataclass
class BackupStore:
    root: str
    records: List[Dict[str, Any]] = field(default_factory=list)

    def put(self, src: str, label: str = "") -> BackupResult:
        try:
            data = open(src, "rb").read()
            dg = hashlib.sha256(data).hexdigest()
            os.makedirs(self.root, exist_ok=True)
            fn = os.path.join(self.root, "%s.%s.bak" % (label or "backup", dg[:12]))
            with open(fn, "wb") as f:
                f.write(data)
            self.records.append({"src": src, "path": fn, "digest": dg,
                                 "size": len(data), "label": label})
            return BackupResult(True, fn, dg, len(data))
        except OSError as exc:
            return BackupResult(False, "", "", 0, str(exc))

    def verify(self, path: str, digest: str) -> bool:
        if not os.path.isfile(path):
            return False
        return hashlib.sha256(open(path, "rb").read()).hexdigest() == digest


def backup_store(src: str, root: str, label: str = "") -> BackupResult:
    return BackupStore(root).put(src, label)


def restore_backup(src: str, dest: str, digest: str) -> bool:
    """校验 digest 通过才恢复；不通过不动 dest。"""
    if not os.path.isfile(src):
        return False
    data = open(src, "rb").read()
    if hashlib.sha256(data).hexdigest() != digest:
        return False
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return True
