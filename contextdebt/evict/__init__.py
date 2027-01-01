"""evict —— 压缩与逐出引擎：四道防线 + 快照 + 回滚。

  compress      对话摘要压缩（前缀 → 摘要）
  evictor       大工具结果卸载（逐出）
  truncate      预压缩参数截断
  overflow      上下文溢出兜底（强制压缩 + 重试一次）
  snapshot      压缩前快照（可回滚）
  rollback      回滚到某个快照
  summary       摘要的「绝不触碰」表与摘要文本构造
  pinned        钉住条目的保护规则
  policy        逐出政策的配置（预算/比例/保护）
  guard_protect 压缩时保护 plan / tasks / permissions（永不触碰表）
  ledger_bridge 把逐出动作接进哈希链账本（审计桥）
"""

from .compress import compress_prefix, assign_sync, summarize_item
from .evictor import Evictor, EvictionPlan
from .truncate import truncate_args, truncate_text, args_tokens
from .overflow import OverflowGuard, is_overflow_error, recover_overflow
from .snapshot import Snapshot, SnapshotStore
from .rollback import RollbackResult, rollback_to, rollback_if_metrics_worse
from .summary import NEVER_COMPACT, SummaryBlock, build_summary
from .pinned import protected_items, is_protected
from .policy import EvictPolicy, load_policy
from .guard_protect import ProtectedState, would_touch_protected
from .ledger_bridge import record_eviction, record_compression

__all__ = [
    "compress_prefix", "assign_sync", "summarize_item",
    "Evictor", "EvictionPlan",
    "truncate_args", "truncate_text", "args_tokens",
    "OverflowGuard", "is_overflow_error", "recover_overflow",
    "Snapshot", "SnapshotStore",
    "RollbackResult", "rollback_to", "rollback_if_metrics_worse",
    "NEVER_COMPACT", "SummaryBlock", "build_summary",
    "protected_items", "is_protected",
    "EvictPolicy", "load_policy",
    "ProtectedState", "would_touch_protected",
    "record_eviction", "record_compression",
]
