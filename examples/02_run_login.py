import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.backends.memory import MemoryBackend
from contextdebt.compile.gate import compile_skill
from contextdebt.config import load_site
from contextdebt.replay.kernel import replay
from contextdebt.ledger import Ledger

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = load_site(os.path.join(ROOT, "configs", "sites", "shop.json"))
with open(os.path.join(ROOT, "skills", "login-checkout", "SKILL.md"), encoding="utf-8") as f:
    plan = compile_skill(f.read())

be = MemoryBackend(site)
led = Ledger()
rep = replay(plan, be, ledger=led, confirm=True)
print("回执:", rep.summary())
assert rep.ok, "登录流程应当通过"
assert "testid:login-submit" in be.clicks
assert len(led.entries) == len(rep.steps)
print("OK 登录并下单")
