import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.config import list_presets, load_preset
from contextdebt.guard.policy import load as load_policy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = list_presets(ROOT)
assert len(names) >= 8, names
for n in names:
    p = load_preset(ROOT, n)
    assert p.name == n
    assert p.max_steps > 0
    assert "https" in p.allow_schemes

strict = load_preset(ROOT, "strict")
assert strict.host_allowed("bank.example.com") is False
assert strict.scheme_allowed("http") is False
ro = load_preset(ROOT, "read-only")
assert ro.action_blocked("click") is True

print("OK 26_policy_presets")
