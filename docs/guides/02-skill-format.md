# 技能文件格式（SKILL.md）

## frontmatter 字段

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| name | ✅ | 技能名（去重、路由用） |
| version | | 默认 1.0.0 |
| summary | | 技能摘要（路由打分用） |
| skills | | 能力声明：`browser:click` / `click:browser` 两种写法都认 |
| tags | | 标签（路由打分用） |

## 步骤字段

| 字段 | 说明 |
| --- | --- |
| action | 动作（白名单 15 个，未知动作解析期拒绝） |
| target | 目标（goto 的 URL / scroll 的像素） |
| value | 填充值 / 按键 |
| assertion | 断言类型 exists/text/visible/hidden/count/url |
| expect | 期望值 |
| selectors | 选择器数组（字符串或对象） |
| destructive | 显式标记破坏性步骤 |
