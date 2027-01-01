"""reason —— 推理链三维度审计（观察扎根 / 动作连贯 / 时间一致）。

设计依据（写进 ADR）：
  任务成功率 ≠ 推理链可靠。高分轨迹的推理链未必比低分轨迹更可靠，
  且可靠性随交互轮次下降（即使最终成功）。所以审计要发生在 trace 上，
  而不是只看最终结果。

三维度：
  grounding   观察扎根性：每句结论是否有当前观测证据支撑
  coherence   动作连贯性：所选动作与推理是否一致
  temporal    时间一致性：是否把已失败动作的旧信念带进后续轮次
"""

from .model import Belief, Claim, TraceEvent, TraceStep
from .grader import DimensionScore, ReasoningReport, grade_trace
from .grounding import score_grounding
from .coherence import score_coherence
from .temporal import score_temporal

__all__ = [
    "Belief", "Claim", "TraceEvent", "TraceStep",
    "DimensionScore", "ReasoningReport", "grade_trace",
    "score_grounding", "score_coherence", "score_temporal",
]
