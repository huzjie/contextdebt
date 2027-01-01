"""账本归因：把账本条目翻译成「为什么这次是 deny」。"""

from __future__ import annotations

from typing import Any, Dict, List

from ..ledger import Entry


def by_subject(entries: List[Entry]) -> Dict[str, List[Entry]]:
    out: Dict[str, List[Entry]] = {}
    for e in entries:
        out.setdefault(e.subject, []).append(e)
    return out


def blocked(entries: List[Entry]) -> List[Dict[str, Any]]:
    return [e.as_dict() for e in entries if e.verdict in ("deny", "error", "ask")]


def narrative(entries: List[Entry], subject: str) -> str:
    es = [e for e in entries if e.subject == subject]
    if not es:
        return "%s：账本里没有记录" % subject
    parts = ["%s=%s" % (e.kind, e.verdict) for e in es]
    return "%s：%d 条记录（%s）" % (subject, len(es), "，".join(parts))
