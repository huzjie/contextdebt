# contextdebt

**智能体上下文债编译器 —— 把「智能体上下文里的每条消息」建账为一笔可量化的「债」，用债务分 + 预算裁决决定压谁 / 逐谁 / 留谁，并全程可回放、可审计。**

上下文不是免费的。每轮对话、每个工具结果、每条系统提示都在占 token 预算、带访问时效、可能被污染。塞得越多，agent 越慢越贵、越容易被过期或无关的旧消息带偏——这就是**上下文债（Context Debt）**。

contextdebt 换了个做法：**给每条消息建一笔「债」，按债务分排序，在预算超限时先裁决再逐出**。

```
上下文消息流（system / user / assistant / tool_result / summary / …）
   ↓  每条消息建模为 DebtItem（tokens / pin / poison / expires / atime / access_count）
建账：计算债务分（pin +1000 / 访问 log boost / 时间衰减 − poison − 过期）
   ↓
裁决：decide_compaction → allow / ask / deny（pin 超预算或可逐出不足 → DENY，fail-closed）
   ↓  四道防线：compress 摘要压缩 / Evictor 卸载大工具结果 / truncate 参数截断 / overflow 兜底
逐出 + 哈希链账本 + append-only 时间旅行审计
   ↓
推理链审计：grounding / coherence / temporal → 综合评分 + 标签
```

---

## 为什么是「债」而不是「截断」

| | 拍脑袋截断 | contextdebt |
| --- | --- | --- |
| 可解释 | ❌ 「取最后 N 条」 | ✅ 每条带债务分：`pin +1000 · 访问 boost · 衰减 · poison −10 · 过期 −5` |
| 保护关键状态 | ❌ 一刀切可能把 plan / todo 截掉 | ✅ `NEVER_COMPACT` 硬保护清单 + 四值裁决 DENY 分支 |
| 可回放 | ❌ 压完就没了 | ✅ append-only ops.jsonl，`state(version)` 回到任意版本 |
| 可审计推理 | ❌ 不知道 agent 为什么这么干 | ✅ grounding / coherence / temporal 三维度审计 |
| 预算可控 | ❌ 靠感觉 | ✅ 水位线调度 safe/warn/trigger/over + 循环压缩直到达目标 |

---

## 快速开始

```bash
git clone https://github.com/huzjie/contextdebt
cd contextdebt

python -m contextdebt version
python -m contextdebt doctor          # 自检（编译 / 守卫 / 账本 / 债务引擎 / 指标 / 推理审计）
python -m contextdebt debt --data '[{"id":"m1","kind":"system","text":"你是助手"},{"id":"m2","kind":"tool_result","text":"..." ,"tokens":4000}]' --json
python -m contextdebt metrics --data '{"snr":0.8,"etu":0.6,"pps":0.9}'
python -m contextdebt audit --data @trace.json --json
python -m contextdebt forecast --history @history.json --budget 8000
python -m contextdebt select "登录账号" --text @doc.md --budget 2000
python -m contextdebt evolve --steps 5
```

一条「上下文债」的最小模型：

```python
from contextdebt.debt import DebtItem, DebtScope, DebtEngine

scope = DebtScope(budget=8000)
engine = DebtEngine(scope)
engine.put(DebtItem(id="sys", kind="system", text="You are an assistant.", tokens=120))
engine.put(DebtItem(id="tool1", kind="tool_result", text="<大量输出>", tokens=5000))
engine.put(DebtItem(id="old", kind="assistant", text="旧回复", tokens=800, hits=1))

# 债务分 + 裁决：该压谁、敢不敢压、能不能逐
for sc in engine.scores(now=1000):
    print(sc["id"], sc["score"])
print(engine.decide(now=1000))        # allow / ask / deny
print(engine.plan(now=1000))          # 逐出计划（哪些条目被压缩/卸载）
```

---

## 架构

17 层单向依赖，每层只准依赖下层（`tools/check_layers.py` 强制）：

```
0  contract     纯函数与模型：canonical digest / 四值裁决 / 文本归一化 / token 估算
1  lex          frontmatter / 选择器 / 能力串 / Markdown 扫描
2  selectors    选择器自愈链（testid → role → label → css → text → nth）
3  ledger       哈希链账本（GENESIS 锚点 + 长度前缀哈希 + 锚点校验 verify_anchored）
4  guard        规则表 / 检测器 / 引擎 / 策略；新增 debt_rules(DBT-01~08) 债守卫
5  compile      Plan 编译（步骤校验 + 预算 + 计划 digest）
6  backends     memory（可复算）/ playwright（真浏览器）/ http（网格）
7  replay       确定性重放：单步执行器 + 内核 + 回执比对
8  approve      ask → 人工确认队列（fail-closed，超时即拒）
9  choose       技能路由（多通道打分 + 确定性 tie-break）
10 explain      裁决解释（每条理由带规则 id）
11 preview      计划预览（文本 / HTML，全部转义）
12 report       回执渲染（md / json / html / card）+ debt_render
13 httpapi      只读 HTTP 服务（/v1/compile /v1/check /v1/debt /v1/metrics /v1/audit /healthz /stats）
14 sdk          一行调用的客户端
15 runtime      管道 / 健康检查
16 cli          命令行（+ cli_v2 新子命令 debt/metrics/audit/forecast/select/evolve）
   evals        旁路（数据侧，只允许 cli 引用）
```

外加包内子系统（同属 0-5 层底座，纯 Python 零依赖）：

```
debt/     上下文债模型：DebtItem / DebtScope / DebtEngine / DebtStore（时间旅行）/ decide_compaction
ranklib/  纯统计工具：mean/std/quantile/entropy/gini/decay/pearson/jaccard/lcs/bm25 + rank
metrics/  质量指标：snr / etu / pps / quality_score（A-D 分级）/ MetricsCollector
decay/    衰减曲线：DecayCurve（exponential/linear/step）/ schedule_expiries / build_timeline
evict/    四道防线：compress / Evictor / truncate / overflow + Snapshot/Rollback + NEVER_COMPACT
reason/   推理链审计：grounding / coherence / temporal + grade_trace + parse_trace
scheduler/ 水位线调度：PRESETS / planner / executor / budget / guard_loop
forecast/ 预算预测：fit_linear / fit_exponential / forecast_budget / risk_level / scenarios
select/   语义切块与选择：chunker / Selector(BM25+MMR) / BudgetPacker
lower/    线路编解码：wire(shared) / http / ws
ops/      多实例运维：Grid（一致性哈希）/ restart / rotate / backup / probe / troubleshoot
```

---

## 可复用要点

> 这一节是写给同行看的：踩过的坑与背后的判断，直接抄。

1. **债务分要可解释，别做黑盒**。`debt_score = base × decay(now − atime) + log(1+access_count)·boost − poison·10 − expired·5`，pin +1000 锚定。每一项都能单独打印，审计时能说清「这条为什么排在前面」。
2. **预算裁决用四值，先裁决再逐出**。`decide_compaction` 返回 allow / ask / deny（复用 ERROR > DENY > ASK > ALLOW 的合并律）。pin 住的条目已经超预算、或可逐出量不足，就是 **DENY**——fail-closed，不赌。ERROR 是独立值：守卫自身异常不能并进 DENY，否则没有「守卫坏了」的信号。
3. **逐出比例上限要 `continue` 不是 `break`**。`max_evict_ratio` 类贪心装箱里，遇到一个「装不下的大条目」应该跳过它去试更小的；写成 break 会直接放弃、可逐出量永远不够，裁决从 ASK 错成 DENY。
4. **时间旅行必须 append-only**。每笔操作（put/touch/pin/evict/revive）写进 ops.jsonl，`state(version)` 从头重放到第 N 步就能回到任意版本；diff 两个版本才有依据。状态迁移和事件必须成对——否则查不出「当初有没有真压过」。
5. **NEVER_COMPACT 是硬保护不是软建议**。plan_mode_state / todo_write_tasks / permission_rules / background_subtasks / raw_session_log 五类即使分数最低也不可压，`would_touch_protected` 在规划阶段就拦。
6. **摘要压缩要保留四节**。SESSION INTENT / SUMMARY / ARTIFACTS / NEXT STEPS——缺任何一节，压完的对话都会丢掉「为什么做 / 做到哪 / 下一步做什么」。
7. **truncate 总长精确等于 limit**。`head=(limit-1)//2; tail=limit-1-head` 再把省略号算进中间，保证输出长度 == limit（早先版本 off-by-one 差 1 个字符）。
8. **语义切块按段落边界**。`## ` 切段，段内不超 max_chars 就整段一块，超长才按句切。按行号硬切会把语义切断。
9. **MMR 的相似度惩罚要真参与打分**。`score()` 原始值可能 >1（命中率+0.15 覆盖加成），代入 MMR 公式前要归一化到 [0,1]，否则完全重复项（div=1）仍会赢过「相关但不同」项。完全重复项 MMR 分 0.7×1−0.3×1=0.4，要低于「相关但不同」项 0.7×1.075−0=0.7525。
10. **省略项必须可见**。BudgetPacker 装不下就丢，但 dropped 列表必须返回——调用方能看见「丢了什么」，而不是以为全装进去了。
11. **中文 bigram 要在 CJK run 上取**。整句是一个 run，直接拿整句取 bigram 永远中不了，得在 CJK 字符连续段上取。
12. **沉默失效的检查器比没有更糟**。`check_deps` / `check_layers` 扫到 0 条 import 直接 FAIL；`check_claims` 每个数字都与实测复核；`doctor` 零组即 ok=False。

---

## 踩坑

| 坑 | 现象 | 解法 |
| --- | --- | --- |
| max_evict_ratio 写错控制流 | 超过上限时 break → 可逐出不足 → 裁决错成 DENY | 遇到装不下的条目 `continue` 跳过，试更小的 |
| 时间旅行没有操作日志 | 压完就没了，回不去 | append-only ops.jsonl + `state(version)` 重放 |
| NEVER_COMPACT 没拦住 | 关键状态被压掉 | `would_touch_protected` 规划期硬拦 + 裁决 DENY |
| 摘要丢节 | 压后丢掉「下一步」 | 固定四节 SESSION INTENT/SUMMARY/ARTIFACTS/NEXT STEPS |
| truncate off-by-one | 输出 18 字符而非 limit 20 | `head=(limit-1)//2; tail=limit-1-head` |
| MMR 原始分 >1 | 完全重复项仍被选中 | 代入公式前 `min(1.0, max(0.0, rel))` |
| MMR 拿错索引 | 去重不生效 | 维护 `max_sim{idx: sim}` 而不是对 selected 重算 |
| BudgetPacker 看不到省略 | 以为全装进去了 | dropped 列表必须返回 |
| 语义切块按行号 | 语义被切断 | 按 `## ` 段落边界，超长才按句切 |

---

## 文件与规模

- 单测 331 条（`python -m unittest discover -s tests -q`）
- 10 份策略预设 / 8 份 JSON Schema / 3 份语料 / 20 篇 ADR / 36 个示例
- 137 个 py 模块（`contextdebt/` 下）
- 10 道门禁（`tools/` 下 10 个脚本）
- 部署：Docker / Compose / K8s / Helm / systemd / nginx
- CI：3 个 GitHub Actions（ci / security / release）

---

## 命令速查

| 命令 | 作用 |
| --- | --- |
| `python -m contextdebt debt --data <json>` | 债务分 / 裁决 / 逐出计划 |
| `python -m contextdebt metrics --data <json>` | snr / etu / pps / quality_score |
| `python -m contextdebt audit --data <trace.json>` | 推理链 grounding / coherence / temporal 审计 |
| `python -m contextdebt forecast --history <json> --budget N` | 预算增长预测 / 风险分级 |
| `python -m contextdebt select "<query>" --text <file> --budget N` | 语义切块 + BM25+MMR 选择 + 预算装配 |
| `python -m contextdebt evolve --steps N` | 多步债务演化 |
| `python -m contextdebt compile <file>` | 编译计划并打印 digest / 警告 |
| `python -m contextdebt doctor` | 自检（8 项） |
| `python scripts/verify_all.py` | 全量验证（编译 / 单测 / 门禁 / 示例） |
| `python tools/healthcheck.py` | 汇总 10 道门禁 |

---

## 后端

| 后端 | 说明 | 依赖 |
| --- | --- | --- |
| `memory` | 确定性内存 DOM（可复算，测试与示例都用它） | 无 |
| `playwright` | 真浏览器（chromium） | `pip install playwright && playwright install chromium` |
| `http` | 远端浏览器网格（`/v1/goto` 等） | `urllib` |

没装 playwright 不会静默降级 —— 会给出明确错误。这是刻意的：`看起来在跑真实浏览器，其实跑的是内存模拟` 是最危险的失败模式。

---

## 许可

MIT
