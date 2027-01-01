import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.runtime import health

cs = health.checks()
assert len(cs) >= 4
for c in cs:
    assert c["ok"], c
assert health.all_ok() is True

print("OK 33_health")
