# 选择器与自愈链

## 六种选择器

```
css:#login
role:button[name=提交]
label:手机号
text:登录
testid:login-submit
nth:3
```

## 自愈链

一个步骤给多个选择器，编译期按优先级排序：

```
testid(90) > role(70) > label(60) > css(50) > text(40) > nth(10)
```

执行时主选择器失败就依次降级，成功降级会记 `degraded=True`，
回执里能看到「降级到备选选择器 css:#q」。

## 关键

链里传进后端的是完整 key（`testid:phone`），不是裸值（`phone`）。
