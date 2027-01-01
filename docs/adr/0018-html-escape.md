# 0018 渲染层全部转义

## 决策

preview 与 report 的 HTML 输出对每个字段 `html.escape`。

## 理由

步骤的 value / description 是用户输入 → 必须转义，防 XSS。
