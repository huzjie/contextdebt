import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.compile.gate import compile_skill
from contextdebt.runtime.pipeline import run_pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = __import__("json").load(open(os.path.join(ROOT, "configs", "sites", "shop.json"),
                                    encoding="utf-8"))
text = open(os.path.join(ROOT, "skills", "login-checkout", "SKILL.md"),
            encoding="utf-8").read()
res = run_pipeline(text, site, confirm=True)
assert res.report.ok, res.report.summary()
ok, problems = res.ledger.verify()
assert ok, problems
assert res.plan.skill.name == "login-checkout"
assert len(res.report.steps) == 5

print("OK 24_full_pipeline")
