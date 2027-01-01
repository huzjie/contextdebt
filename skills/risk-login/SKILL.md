---
name: risk-login
version: 1.0.0
summary: 有风险的登录流程：直接提交密码按钮，用来演示守卫拦截
tags: [login, risky]
skills:
  - browser:fill
  - browser:click
---

# 风险登录（演示用）

这个技能一提交就会被守卫拦下（CNF-01 / ACT-04），
用来演示「拒绝必须带理由」——被拒绝时能说清是哪条规则。

```json
[
  {"action": "goto", "target": "https://shop.example.com/login"},
  {"action": "fill", "value": "secret",
   "selectors": ["css:#password"]},
  {"action": "click", "selectors": ["css:#submit"]}
]
```
