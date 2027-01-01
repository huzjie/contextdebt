# CHANGELOG

## 1.0.0 — 2027-01-01

首个版本：智能体上下文债编译器。

### 新增

- 上下文债模型（debt）：DebtItem / DebtScope / DebtEngine / DebtStore / decide_compaction（allow/ask/deny）
- 债务分（debt_score）：pin +1000 / 访问 log boost / 时间衰减 / poison −10 / expired −5
- 四道逐出防线（evict）：compress 摘要压缩（四节）/ Evictor 卸载大工具结果 / truncate 参数截断 / overflow 兜底
- NEVER_COMPACT 硬保护清单：plan_mode_state / todo_write_tasks / permission_rules / background_subtasks / raw_session_log
- 时间旅行审计（debt.store）：append-only ops.jsonl，state(version) / history / diff / stats
- 衰减曲线（decay）：exponential / linear / step（never / slow / normal / fast / linear-20 / step-15）
- 上下文质量指标（metrics）：snr / etu / pps / quality_score（A-D 分级）
- 推理链三维度审计（reason）：grounding / coherence / temporal + grade_trace
- 水位线调度（scheduler）：safe/warn/trigger/over + PRESETS + run_guard_loop
- 预算预测（forecast）：fit_linear / fit_exponential / forecast_budget / risk_level / scenarios
- 语义切块与选择（select）：chunker / Selector（BM25+MMR）/ BudgetPacker
- 债守卫（guard）：DBT-01~08 规则 / 四值裁决
- 哈希链账本（ledger）：GENESIS 锚点 + 长度前缀哈希 + 锚点校验 verify_anchored
- 只读 HTTP 服务（httpapi）：/v1/debt /v1/metrics /v1/audit 等 + SDK + 管道
- CLI：debt / metrics / audit / forecast / select / evolve / compile / check / doctor / version
- 331 条单测 / 36 个示例 / 8 份 schema / 3 份语料 / 20 篇 ADR / 10 道门禁 / 137 个 py 模块

### 修复（开发期真踩到的）

- `max_evict_ratio` 超过上限写成 break → 可逐出不足、裁决错成 DENY → 改 `continue` 跳过试更小
- `truncate_text` off-by-one（输出 18 字符而非 limit 20） → `head=(limit-1)//2; tail=limit-1-head`
- MMR 原始分 >1 导致完全重复项仍被选中 → 代入公式前归一化到 [0,1]
- MMR 拿错索引（对 selected 下标重算相似度）→ 维护 `max_sim{idx: sim}`
- `BudgetPacker` 对 dict 条目取 token 错 → 支持 dict 读取 tokens
- `semantic_chunks` 按行切 → 按 `## ` 段落边界、超长才按句切
- `decide_compaction` 未导出 `decide` → 导出 `decide_compaction`
- `DimensionScore` 循环导入 → 移到 `model.py`
- 哈希链首条篡改只断锚点 → 新增 `verify_anchored(anchors)` 锚点校验
