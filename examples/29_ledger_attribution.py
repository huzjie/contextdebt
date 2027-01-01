import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.explain.account import by_subject, blocked, narrative
from contextdebt.ledger import Ledger

led = Ledger()
led.extend("compile", "demo")
led.extend("step", "demo.s000", verdict="allow")
led.extend("step", "demo.s001", verdict="deny")
entries = led.entries
g = by_subject(entries)
assert "demo.s001" in g
b = blocked(entries)
assert len(b) == 1
assert "demo" in narrative(entries, "demo")

print("OK 29_ledger_attribution")
