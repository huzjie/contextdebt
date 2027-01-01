import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 汇总检查：所有示例文件都存在且编号连续
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ex = os.path.join(ROOT, "examples")
files = sorted(f for f in os.listdir(ex) if f.endswith(".py") and not f.startswith("_"))
nums = [int(f[:2]) for f in files]
assert nums == list(range(1, len(nums) + 1)), nums
assert len(files) >= 30, len(files)

print("OK 36_examples_index")
