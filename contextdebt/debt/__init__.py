"""debt —— 上下文债（Context Debt）的底层模型、账本与裁决引擎。

核心命题：上下文里每一条消息都是一笔「债」——它占着 token、会过期、
需要偿还（被压缩/摘要/丢弃）。本子系统把「债」显式建模：

    atime        最近访问时间（LRU 的依据）
    access_count 被引用次数（越常引用越该保留）
    expires      过期时间（技能自带 expires 字段，过期任务退休）
    poison       该条是否来自不可信来源（未验证即不可信）

三层：model（纯数据）→ store（持久化）→ engine（打分 + 四值裁决）。
"""

from .model import DebtItem, DebtLedger, DebtReport, DebtScope
from .store import DebtStore
from .engine import DebtEngine, CompactionPlan, debt_score, decide_compaction

__all__ = [
    "DebtItem", "DebtLedger", "DebtReport", "DebtScope",
    "DebtStore", "DebtEngine", "CompactionPlan", "debt_score",
    "decide_compaction",
]
