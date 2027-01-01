# 15 个动作

| 动作 | 说明 |
| --- | --- |
| goto | 打开 URL |
| click | 点击元素 |
| fill | 填值 |
| press | 按键 |
| select | 下拉选择 |
| check | 勾选 |
| uncheck | 取消勾选 |
| hover | 悬停 |
| scroll | 滚动 |
| waitFor | 等待元素 |
| extract | 提取文本 / 属性 |
| assert | 断言 |
| snapshot | 快照 |
| restore | 恢复快照 |
| screenshot | 截图 |

动作是白名单：不在表里的 `action` 在**解析阶段**就被 `SpecError` 拒绝。
