import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.compile.loader import load_plan_file
from contextdebt.preview import preview, render_html, render_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = load_plan_file(os.path.join(ROOT, "skills", "login-checkout", "SKILL.md"))
p = preview(plan)
assert p["skill"] == "login-checkout"
assert p["steps"]
txt = render_text(plan)
assert "login-checkout" in txt
html = render_html(plan)
assert "<table>" in html and "<script>" not in html

print("OK 17_preview")
