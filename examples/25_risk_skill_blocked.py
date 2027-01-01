import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.loader import load_plan_file
from contextdebt.config import load_site
from contextdebt.replay.kernel import replay

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
plan = load_plan_file(os.path.join(ROOT, "skills", "risk-login", "SKILL.md"))
rep = replay(plan, MemoryBackend(site), confirm=False)  # 未确认 → 阻断
assert not rep.ok
assert rep.blocked_count >= 1
blocked = [s for s in rep.steps if s.status == "blocked"]
assert "CNF" in blocked[0].detail or "提交" in blocked[0].detail

print("OK 25_risk_skill_blocked")
