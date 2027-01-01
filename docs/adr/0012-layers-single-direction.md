# 0012 分层单向依赖

## 决策

17 层单向，`tools/check_layers.py` 强制；扫到 0 条 import 必须 FAIL。

## 理由

沉默失效的检查器比没有更糟。
