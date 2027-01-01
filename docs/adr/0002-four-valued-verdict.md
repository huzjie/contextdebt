# 0002 四值裁决：ERROR 是独立的值

## 决策

`allow / ask / deny / error`，合并律 `ERROR > DENY > ASK > ALLOW`。

## 理由

把 error 并进 deny，会让「守卫自己坏了」这个信号消失 —— 调用方分不清
「策略禁止」和「守卫挂了」。ASK 默认 fail-closed（不自动放行）。
