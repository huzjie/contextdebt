# 0014 memory 后端不是「假的」

## 决策

`MemoryBackend` 实现完整协议（goto/click/fill/extract/snapshot/…），
站点描述是 JSON。

## 理由

它让「编译 → 守卫 → 重放」可以完全脱离真实浏览器验证；
真实后端只是把同一份协议换成 Page。
