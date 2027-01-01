# 0015 没装 playwright 不静默降级

## 决策

`PlaywrightBackend.__init__` 里 ImportError 直接抛 `BackendError`。

## 理由

`看起来在跑真实浏览器，其实跑的是内存模拟` 是最危险的失败模式。
