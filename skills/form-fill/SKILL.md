---
name: form-fill
version: 1.0.0
summary: 通用表单填写：按字段逐项 fill，提交前做一次断言
tags: [form, fill, generic]
skills:
  - browser:fill
  - browser:click
---

# 通用表单填写

这个技能演示「自愈链」的写法：每个字段都给了 testid / css / label 三种定位方式。

```json
[
  {"action": "goto", "target": "https://shop.example.com/form"},
  {"action": "fill", "value": "张三",
   "selectors": ["testid:name", "css:#name", "label:姓名"]},
  {"action": "fill", "value": "13800000000",
   "selectors": ["testid:phone", "css:#phone", "label:手机号"]},
  {"action": "select", "value": "上海",
   "selectors": ["testid:city", "css:#city"]},
  {"action": "check", "selectors": ["testid:agree", "css:#agree"]},
  {"action": "click", "selectors": ["testid:submit", "css:#submit"]},
  {"action": "assert", "assertion": "text", "expect": "提交成功",
   "selectors": ["testid:toast"]}
]
```
