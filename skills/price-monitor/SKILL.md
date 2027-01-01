---
name: price-monitor
version: 1.0.0
summary: 商品价格监控：打开详情页，提取价格与库存
tags: [price, monitor, product]
skills:
  - browser:extract
---

# 价格监控

```json
[
  {"action": "goto", "target": "https://shop.example.com/product/42"},
  {"action": "waitFor", "selectors": ["testid:price", "css:.price"]},
  {"action": "extract", "assertion": "text", "selectors": ["testid:price"]},
  {"action": "extract", "assertion": "text", "selectors": ["testid:stock"]}
]
```
