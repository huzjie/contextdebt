"""scheduler —— 上下文预算调度器：四道防线的编排与水位线。

  policies  预设政策（默认 / 激进 / 保守 / 只读）
  watermark 水位线（80% 触发 / 60% 目标 / 对齐 4 的倍数）
  planner   压缩计划：先算什么、谁先被逐出
  executor  执行：调 evict 子系统真正动手
  budget    预算记账（before / after / 回收）
  guard_loop 循环：直到降到目标水位线或无可逐出
"""

from .policies import PRESETS, SchedulerPolicy, default_policy, policy_named
from .watermark import Watermark, align_down, align_up, crossings, make_watermark, next_watermark
from .planner import CompactionPlanV2, plan_compaction
from .executor import ExecutionResult, execute_plan
from .budget import BudgetLedger, BudgetSnapshot
from .guard_loop import GuardLoopResult, run_guard_loop

__all__ = [
    "PRESETS", "SchedulerPolicy", "default_policy", "policy_named",
    "Watermark", "align_down", "align_up", "crossings", "make_watermark",
    "next_watermark",
    "CompactionPlanV2", "plan_compaction",
    "ExecutionResult", "execute_plan",
    "BudgetLedger", "BudgetSnapshot",
    "GuardLoopResult", "run_guard_loop",
]
