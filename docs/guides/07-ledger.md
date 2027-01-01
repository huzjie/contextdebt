# 哈希链账本

## 结构

每条记录：

```
seq / ts / kind / subject / digest / verdict / tokens / prev_hash / entry_hash
```

`entry_hash = sha256(seq|ts|kind|subject|digest|verdict|tokens|prev_hash)`。

## 能抓什么

- 改字段 → entry_hash 对不上
- 删条目 → 下一条 prev_hash 不衔接
- 换顺序 → seq 不等于下标
- 锚点被改 → 首条 prev_hash 不是 GENESIS

## 抓不了什么（写进文档）

改首条只断锚点、不破后续 —— GENESIS 是外置常量。
