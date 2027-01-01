import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.loader import load_plan_file
from contextdebt.config import load_site
from contextdebt.replay.kernel import replay
from contextdebt.report import render_md, render_json, render_html, card

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
plan = load_plan_file(os.path.join(ROOT, "skills", "order-extract", "SKILL.md"))
rep = replay(plan, MemoryBackend(site), confirm=True)
assert rep.ok, rep.summary()

md = render_md.render(rep)
assert rep.skill in md and "plan_digest" in md
js = render_json.render(rep)
assert '"skill"' in js
html = render_html.render(rep)
assert "<table>" in html
lines = card.card(rep)
assert lines

print("OK 18_report_render")
