import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.approve.queue import ApprovalQueue
from contextdebt.approve.gate import ApprovalGate
from contextdebt.contract.verdict import Decision, ASK, ALLOW, DENY

q = ApprovalQueue(ttl_seconds=600)
req = q.submit("skill.click", "CNF-01", ASK)
assert req.state == "pending"
assert q.resolve(req.rid) == "pending"

assert q.approve(req.rid) is True
assert q.resolve(req.rid) == "approved"
assert q.approve(req.rid) is False  # 幂等：已决策不可改

# 审批门：已批准 → allow
gate = ApprovalGate(q)
d = gate.gate("skill.click", Decision(ASK, ("需确认",), "CNF-01", ""))
assert d.verdict == ALLOW

# 超时 → deny（fail-closed）
q2 = ApprovalQueue(ttl_seconds=0)
r2 = q2.submit("s", "r", ASK)
assert q2.resolve(r2.rid, now=r2.created_at + 1) == "expired"

print("OK 14_approval_queue")
