import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.compile.budget import Budget, enforce
from contextdebt.contract.errors import BudgetError
from contextdebt.contract.models import Step

steps = [Step(i, "goto", target="https://a.example/") for i in range(3)]
b = Budget(max_steps=2, max_tokens=1000)
ok, why = b.check(steps)
assert not ok and "步骤数" in why

b2 = Budget(max_steps=10, max_tokens=1000)
ok2, why2 = b2.check(steps)
assert ok2, why2

try:
    enforce(b, steps)
    raise AssertionError("应当抛 BudgetError")
except BudgetError:
    pass

print("OK 09_budget_gate")
