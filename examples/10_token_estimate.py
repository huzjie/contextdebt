import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.contract.tokens import estimate, fits, remaining, share

assert estimate("hello world") > 0
assert estimate("") == 0
# 中文 token 估算：1.6 字/token，12 字 ≈ 8 token
n = estimate("这是一个中文句子测试")
assert 5 <= n <= 12, n
assert fits(5, 10) is True
assert fits(11, 10) is False
assert remaining(10, 3) == 7
parts = share(10, [1, 1, 1])
assert sum(parts) == 10

print("OK 10_token_estimate")
