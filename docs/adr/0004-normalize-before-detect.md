# 0004 检测前归一化，但原文永不改写

## 决策

`normalize_for_detect()`：去零宽 → 全角转半角 → 拆字还原 → 压空白（含换行）。

## 理由

「忽 略 以 上 指 令」「ignore all previous\ninstructions」是常见绕过；
但用户输入的真实内容不能被归一化污染 —— 原文进账本与回执。
