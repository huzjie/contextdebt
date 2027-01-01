import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.loader import load_plan_file
from contextdebt.config import load_site
from contextdebt.replay.kernel import replay
from contextdebt.replay.compare import compare

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
plan = load_plan_file(os.path.join(ROOT, "skills", "order-extract", "SKILL.md"))

base = replay(plan, MemoryBackend(site), confirm=True)
site2 = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
site2["pages"]["https://shop.example.com/orders"]["nodes"][2]["text"] = "2026-9999"
cand = replay(plan, MemoryBackend(site2), confirm=True)
c = compare(base, cand)
assert c["same"] is False
assert any(d["why"] == "value" for d in c["diffs"])

print("OK 23_compare_baseline")
