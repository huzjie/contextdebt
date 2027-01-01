import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
from contextdebt.choose.registry import Registry
from contextdebt.choose.router import route

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg = Registry(os.path.join(ROOT, "skills"))
n = reg.load_dir()
assert n >= 8, n

top, hits = route(reg.all(), "帮我登录然后下单")
assert top.name == "login-checkout", (top, hits)
assert top.score > 0

# 无技能命中 → 返回空
top2, _ = route(reg.all(), "讲个笑话", threshold=999)
assert top2.name == ""

print("OK 15_route_skill")
