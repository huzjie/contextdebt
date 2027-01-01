import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.ledger import Ledger, GENESIS

led = Ledger()
led.extend("compile", "skill-a")
led.extend("step", "skill-a.s000")
led.extend("step", "skill-a.s001")
ok, problems = led.verify()
assert ok, problems
assert led.entries[0].prev_hash == GENESIS

# 改字段 → 被抓住
e = led.entries[1]
object.__setattr__(e, "verdict", "deny")
ok2, problems2 = led.verify()
assert not ok2 and problems2

print("OK 11_ledger_hash_chain")
