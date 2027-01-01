# 0006 守卫异常 → ERROR，不能并进 DENY

## 决策

`check_text` 的 try/except 把异常包成 `Decision(ERROR)`。

## 理由

ERROR 的语义是「守卫没跑完」，与「跑完了结论是拒绝」是两件事。
