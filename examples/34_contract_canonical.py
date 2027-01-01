import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextdebt.contract.canonical import digest, digest_parts, dumps

a = {"b": 1, "a": [2, 3]}
b = {"a": [2, 3], "b": 1}
assert digest(a) == digest(b)
assert digest_parts("a", "bc") != digest_parts("ab", "c")
assert dumps(a) == '{"a":[2,3],"b":1}'

print("OK 34_contract_canonical")
