import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import tempfile
from contextdebt.ledger import Ledger, load_entries

tmp = os.path.join(tempfile.mkdtemp(), "ledger.jsonl")
led = Ledger(tmp)
led.extend("step", "s000")
led.extend("step", "s001")
assert os.path.isfile(tmp)

led2 = Ledger(tmp)
ok, problems = led2.verify()
assert ok, problems
assert len(led2.entries) == 2
assert led2.entries[1].prev_hash == led2.entries[0].entry_hash

print("OK 13_ledger_persist")
