# 0009 confirm 的语义

## 决策

- `confirm=True`：本次调用已过人工确认，ask 降为 allow
- `confirm=False / None`：ask 保持 ask（fail-closed），不把 allow 抬成 ask

## 理由

「没有确认」不等于「拒绝一切」—— 那会让任何流程都跑不起来。
