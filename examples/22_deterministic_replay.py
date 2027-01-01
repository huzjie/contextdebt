import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.loader import load_plan_file
from contextdebt.config import load_site
from contextdebt.replay.kernel import replay, digest_report
from contextdebt.replay.compare import compare

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
plan = load_plan_file(os.path.join(ROOT, "skills", "login-checkout", "SKILL.md"))

r1 = replay(plan, MemoryBackend(site), confirm=True)
r2 = replay(plan, MemoryBackend(site), confirm=True)
assert digest_report(r1) == digest_report(r2), "两次回执必须一致"
c = compare(r1, r2)
assert c["same"] is True, c["diffs"]

print("OK 22_deterministic_replay")
