# 贡献指南

## 开发环境

```bash
python -m unittest discover -s tests -q
python scripts/verify_all.py
```

零第三方依赖，不需要虚拟环境也能跑。

## 分层约定

`tools/check_layers.py` 强制 17 层单向：低层不得 import 高层。
`evals/` 是旁路层，只允许 cli 引用。

## 改规则的流程

1. 改 `contextdebt/guard/rules.py`
2. 在 `corpora/` 加语料（至少一条正例 + 一条反例）
3. `python tools/check_corpus.py`
4. 数字变了就同步 README，再 `python tools/check_claims.py`

## 提交

一次提交一个主题；改完跑一遍 `scripts/verify_all.py`。
