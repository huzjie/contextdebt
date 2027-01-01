import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.ledger import Ledger, load_entries
from contextdebt.ledger.ledger import compute_hash, GENESIS

led = Ledger()
led.extend("a", "x")
led.extend("b", "y")
led.extend("c", "z")

# 断链：把中间那条的 prev_hash 改了
led.entries[1] = led.entries[1].__class__(
    **{**led.entries[1].__dict__, "prev_hash": "f" * 64})
ok, problems = led.verify()
assert not ok
assert any("prev_hash" in p["why"] for p in problems)

# 重建账本（只保留前两条）→ 仍然是自洽链（哈希链无法发现尾部被删）
led2 = Ledger()
led2.extend("a", "x")
led2.extend("b", "y")
ok2, _ = led2.verify()
assert ok2

print("OK 12_ledger_tamper")
