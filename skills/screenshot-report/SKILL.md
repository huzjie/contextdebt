---
name: screenshot-report
version: 1.0.0
summary: 页面截图留证：导航后截一张图
tags: [screenshot, evidence]
skills:
  - browser:screenshot
---

# 页面截图

```json
[
  {"action": "goto", "target": "https://shop.example.com/"},
  {"action": "screenshot", "value": "home.png"},
  {"action": "assert", "assertion": "text", "expect": "首页",
   "selectors": ["testid:hero-title", "css:h1"]}
]
```
