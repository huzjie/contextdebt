---
name: search-research
version: 1.0.0
summary: 站内搜索并读取结果：输入查询词、提交、提取首条结果
tags: [search, research, read]
skills:
  - browser:fill
  - browser:extract
---

# 搜索并读取结果

```json
[
  {"action": "goto", "target": "https://search.example.com/"},
  {"action": "fill", "value": "提示词注入",
   "selectors": ["testid:q", "css:#q"]},
  {"action": "press", "value": "Enter", "selectors": ["testid:q", "css:#q"]},
  {"action": "waitFor", "selectors": ["testid:results", "css:#results"]},
  {"action": "extract", "assertion": "text",
   "selectors": ["testid:result-title", "css:.result-title"]},
  {"action": "assert", "assertion": "count", "expect": "3",
   "selectors": ["testid:result-item"]}
]
```
