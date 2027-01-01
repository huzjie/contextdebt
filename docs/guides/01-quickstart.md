# 快速开始

## 安装

```bash
git clone https://github.com/huzjie/contextdebt
cd contextdebt
python -m contextdebt doctor
```

## 第一个技能

`SKILL.md` 分前后两段：`---` 包起来的 frontmatter + 正文里的步骤 JSON。

```markdown
---
name: hello
version: 1.0.0
summary: 打开首页并断言标题
---

```json
[
  {"action": "goto", "target": "https://shop.example.com/"},
  {"action": "assert", "assertion": "text", "expect": "首页",
   "selectors": ["testid:hero-title", "css:h1"]}
]
```
```

## 跑起来

```bash
python -m contextdebt compile skills/hello/SKILL.md
python -m contextdebt run skills/hello/SKILL.md --site configs/sites/shop.json
```
