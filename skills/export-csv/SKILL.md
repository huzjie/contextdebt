---
name: export-csv
version: 1.0.0
summary: 导出报表：点击导出按钮并断言下载提示
tags: [export, csv, report]
skills:
  - browser:click
  - browser:assert:*
---

# 导出报表

```json
[
  {"action": "goto", "target": "https://shop.example.com/reports"},
  {"action": "click", "selectors": ["testid:export-btn", "css:#export-btn"]},
  {"action": "assert", "assertion": "text", "expect": "导出成功",
   "selectors": ["testid:toast"]}
]
```
