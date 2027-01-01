"""decay —— 上下文衰减律：每条债什么时候过期、按什么规律衰减。

  model      衰减曲线（指数 / 线性 / 阶梯）、到期判定
  curve      曲线选择与参数归一
  schedule   调度：给一组条目算「下一个过期时刻」
  timeline   时间线：把事件按时间排列成可读的审计序列
"""

from .model import DecayCurve, ExpiryDecision, decay_factor, expiry_of, is_expired
from .curve import CURVES, curve_for, decay_at
from .schedule import ExpirySchedule, next_expiry, schedule_expiries
from .timeline import TimelineEvent, Timeline, build_timeline

__all__ = [
    "DecayCurve", "ExpiryDecision", "decay_factor", "expiry_of", "is_expired",
    "CURVES", "curve_for", "decay_at",
    "ExpirySchedule", "next_expiry", "schedule_expiries",
    "TimelineEvent", "Timeline", "build_timeline",
]
