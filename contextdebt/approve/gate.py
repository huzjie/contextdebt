"""审批门：把 ask 转成「有条件的放行」。"""

from __future__ import annotations

from typing import List, Optional

from ..contract.verdict import ALLOW, ASK, Decision
from .queue import ApprovalQueue, ApprovalRequest


class ApprovalGate:
    def __init__(self, queue: Optional[ApprovalQueue] = None) -> None:
        self.queue = queue or ApprovalQueue()

    def gate(self, subject: str, decision: Decision) -> Decision:
        """judge: ask 且人工已批准 → allow；否则保持原样（fail-closed）。"""
        if decision.verdict != ASK:
            return decision
        req = self.queue.submit(subject, decision.rule or "ask", ASK)
        state = self.queue.resolve(req.rid)
        if state == "approved":
            return Decision(ALLOW, decision.reasons + ("人工已批准",),
                            decision.rule, decision.detail)
        if state == "expired":
            return Decision("deny", decision.reasons + ("审批超时（fail-closed）",),
                            decision.rule, decision.detail)
        return decision

    def pending_subjects(self) -> List[str]:
        return [r.subject for r in self.queue.pending()]
