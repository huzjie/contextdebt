# 0008 选择器优先级缺省自动补

## 决策

`Selector.__post_init__` 里 priority==0 时按 kind 补默认值。

## 理由

不补的话 `Selector("testid","x")` 和 `Selector("css","#a")` 同级（都是 0），
自愈链首项变成最脆的 css —— 而且不报错。
