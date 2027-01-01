"""审批队列：ask 裁决挂起，等待人工确认。

默认 fail-closed：队列里的条目在 TTL 内没人批，超时即视为拒绝。
每条请求带 request_state 指纹，重复提交同一请求不会重复入队（幂等）。
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

DEFAULT_TTL_SECONDS = 24 * 3600


@dataclass
class ApprovalRequest:
    rid: str
    subject: str
    reason: str
    verdict: str
    created_at: float
    ttl_seconds: int = DEFAULT_TTL_SECONDS
    state: str = "pending"      # pending / approved / rejected / expired
    decided_at: Optional[float] = None

    def expired(self, now: Optional[float] = None) -> bool:
        t = time.time() if now is None else now
        return (t - self.created_at) > self.ttl_seconds

    def as_dict(self) -> dict:
        return {
            "rid": self.rid, "subject": self.subject, "reason": self.reason,
            "verdict": self.verdict, "created_at": self.created_at,
            "ttl_seconds": self.ttl_seconds, "state": self.state,
            "decided_at": self.decided_at,
        }


def request_id(subject: str, reason: str, verdict: str) -> str:
    h = hashlib.sha256()
    h.update(("%s|%s|%s" % (subject, reason, verdict)).encode("utf-8"))
    return h.hexdigest()[:20]


class ApprovalQueue:
    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        self.ttl_seconds = ttl_seconds
        self._items: Dict[str, ApprovalRequest] = {}

    def submit(self, subject: str, reason: str, verdict: str = "ask") -> ApprovalRequest:
        rid = request_id(subject, reason, verdict)
        if rid in self._items:
            return self._items[rid]
        req = ApprovalRequest(rid, subject, reason, verdict, time.time(),
                              self.ttl_seconds)
        self._items[rid] = req
        return req

    def approve(self, rid: str, now: Optional[float] = None) -> bool:
        req = self._items.get(rid)
        if req is None or req.state != "pending":
            return False
        req.state = "approved"
        req.decided_at = time.time() if now is None else now
        return True

    def reject(self, rid: str, now: Optional[float] = None) -> bool:
        req = self._items.get(rid)
        if req is None or req.state != "pending":
            return False
        req.state = "rejected"
        req.decided_at = time.time() if now is None else now
        return True

    def resolve(self, rid: str, now: Optional[float] = None) -> str:
        """给调用方的最终答案。过期即 expired（fail-closed）。"""
        req = self._items.get(rid)
        if req is None:
            return "missing"
        if req.state == "pending" and req.expired(now):
            req.state = "expired"
        return req.state

    def pending(self) -> List[ApprovalRequest]:
        return [r for r in self._items.values() if r.state == "pending"]

    def all(self) -> List[ApprovalRequest]:
        return list(self._items.values())

    def snapshot(self) -> Dict[str, Any]:
        return {r.rid: r.as_dict() for r in self._items.values()}
