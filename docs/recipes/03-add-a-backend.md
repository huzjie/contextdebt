# 配方：加一个后端

## 1. 继承 `backends/base.py` 的 `Backend`

实现 goto / click / fill / press / select / check / hover / scroll /
wait_for / extract / snapshot / restore / screenshot。

## 2. 在 `backends/registry.py` 注册

```python
register("mybackend", MyBackend)
```

## 3. 注意事项

- 选择器传进来的是**完整 key**（`testid:q`），不是裸值
- 找不到元素抛 `NotFound`
- 不要静默降级到 memory 后端
