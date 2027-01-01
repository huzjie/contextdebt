---
name: data-scrape
version: 1.0.0
summary: 列表页抓取：滚动加载后提取多条记录
tags: [scrape, list, scroll]
skills:
  - browser:scroll
  - browser:extract
---

# 列表页抓取

```json
[
  {"action": "goto", "target": "https://shop.example.com/products"},
  {"action": "scroll", "target": "800"},
  {"action": "waitFor", "selectors": ["testid:product-list", "css:#product-list"]},
  {"action": "extract", "assertion": "text",
   "selectors": ["testid:product-name", "css:.product-name"]}
]
```
