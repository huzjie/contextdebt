import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.config import load_site
from contextdebt.guard.policy import load

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pol = load({
    "allow_hosts": ["*.shop.example.com"],
    "deny_hosts": ["*.bank.example.com"],
    "allow_schemes": ["https"],
})

assert pol.host_allowed("shop.example.com") is True
assert pol.host_allowed("www.shop.example.com") is True
assert pol.host_allowed("evil.example.com") is False
assert pol.host_allowed("bank.example.com") is False
assert pol.scheme_allowed("https") is True
assert pol.scheme_allowed("javascript") is False
assert pol.action_blocked("eval") is False

print("OK 05_guard_policy_host")
