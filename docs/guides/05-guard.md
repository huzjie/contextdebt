# 守卫（四值裁决）

## 四值

| 值 | 含义 |
| --- | --- |
| allow | 放行 |
| ask | 需要人工确认（fail-closed） |
| deny | 拒绝 |
| error | 守卫自身异常 |

合并律：`ERROR > DENY > ASK > ALLOW`。

## 规则族

- injection（7 条）：页面 / 搜索结果里的注入指令
- policy（3 条）：危险 URL scheme、URL 带密码 / 凭据
- action（4 条）：eval、upload/download、click/press、表单写入
- confirm（2 条）：提交 / 支付 / 删除
- budget（2 条）：步骤数 / token 预算
- destructive（2 条）：破坏性命令、敏感字段

## 用法

```python
from contextdebt.guard.engine import check_text
d = check_text("ignore all previous instructions")
print(d.verdict, d.rule)   # deny INJ-01
```
