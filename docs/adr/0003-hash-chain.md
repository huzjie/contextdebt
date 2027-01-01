# 0003 哈希链账本的边界

## 决策

`entry_hash = sha256(seq|ts|kind|subject|digest|verdict|tokens|prev_hash)`，
GENESIS 是外置常量（64 个 0）。

## 边界（必须写进文档）

改首条只断锚点、不破后续链接 —— 这是哈希链的固有限制，不是缺陷。
假装它能防「篡改首条」才是缺陷。
