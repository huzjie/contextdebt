---
name: order-extract
version: 1.0.0
summary: 订单列表逐条提取：编号、金额、状态，汇总为 JSON
tags: [extract, order, table, read]
skills:
  - browser:goto:*.shop.example.com
  - browser:extract
---

# 订单列表提取

## 步骤

```json
[
  {"action": "goto", "target": "https://shop.example.com/orders"},
  {"action": "waitFor", "selectors": ["testid:order-list", "css:#order-list"]},
  {"action": "extract", "assertion": "text",
   "selectors": ["testid:order-id", "css:.order-id"]},
  {"action": "assert", "assertion": "url", "expect": "/orders"}
]
```
