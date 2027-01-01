# 0007 选择器自愈链

## 决策

`testid(90) > role(70) > label(60) > css(50) > text(40) > nth(10)`，
同分按 `(kind, value)` 升序稳定排序。

## 关键细节

链里传进后端的是完整 key（`testid:phone`），不是 `Selector.value`（`phone`）。
传裸值会让 testid / role / label / text 在真实后端里静默失效。
