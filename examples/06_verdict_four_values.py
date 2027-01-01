import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.contract.verdict import ALLOW, ASK, DENY, ERROR, combine, Decision
from contextdebt.guard.engine import decide
from contextdebt.guard.detectors import Finding

# 合并律：ERROR > DENY > ASK > ALLOW
assert combine(ALLOW, DENY) == DENY
assert combine(DENY, ERROR) == ERROR
assert combine(ASK, ALLOW) == ASK
assert combine(ERROR, ASK) == ERROR

# 规则命中 → 最严
fs = [Finding("X-1", "injection", 2, "ask", "手写 ask"),
      Finding("X-2", "action", 4, "deny", "手写 deny")]
d = decide(fs)
assert d.verdict == DENY
assert d.rule == "X-1,X-2"

# 空发现 → allow
assert decide([]).verdict == ALLOW

print("OK 06_verdict_four_values")
