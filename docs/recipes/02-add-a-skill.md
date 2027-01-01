# 配方：写一个技能

## 1. 建目录 `skills/<name>/SKILL.md`

## 2. 写 frontmatter + 步骤 JSON

步骤里每个交互动作都尽量给**多个**选择器（自愈链）：

```json
{"action": "fill", "value": "张三",
 "selectors": ["testid:name", "css:#name", "label:姓名"]}
```

## 3. 编译并预览

```bash
python -m contextdebt compile skills/<name>/SKILL.md
python -m contextdebt preview skills/<name>/SKILL.md
```

## 4. 用 memory 后端跑通

```bash
python -m contextdebt run skills/<name>/SKILL.md     --site configs/sites/shop.json --confirm
```

## 关键

先跑 memory 后端，再换 playwright。memory 后端能复算，
出问题也更好定位。
