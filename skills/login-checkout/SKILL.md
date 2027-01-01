---
name: login-checkout
version: 1.0.0
summary: 电商登录并下单：填表、提交、确认订单、断言成功文案
tags: [login, checkout, form, ecommerce]
skills:
  - browser:goto:*.shop.example.com
  - browser:fill
  - browser:click
  - browser:assert:*
---

# 登录并下单

## 什么时候用

用户说「帮我登录 shop.example.com 然后下单」时使用。

## 步骤

```json
[
  {"action": "goto", "target": "https://shop.example.com/login", "description": "打开登录页"},
  {"action": "fill", "value": "13800000000",
   "selectors": ["testid:phone", "css:#phone", "label:手机号"]},
  {"action": "fill", "value": "••••••",
   "selectors": ["testid:password", "css:#password", "label:密码"]},
  {"action": "click", "selectors": ["testid:login-submit", "css:#login-submit"],
   "description": "提交登录"},
  {"action": "assert", "assertion": "text", "expect": "登录成功",
   "selectors": ["testid:toast"]}
]
```

## 注意

- 提交按钮是 `ask` 类动作（CNF-01），需要人工确认；
- 口令值不写明文，由运行时注入。
