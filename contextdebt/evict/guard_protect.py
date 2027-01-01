"""evict.guard_protect —— 压缩时「绝不触碰」的状态保护（与 summary.NEVER_COMPACT 对齐）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .summary import NEVER_COMPACT


@dataclass
class ProtectedState:
    """AgentState 里与对话无关、压缩通路必须透明的那部分状态。"""

    plan_mode: Dict[str, Any] = field(default_factory=dict)
    tasks: List[Dict[str, Any]] = field(default_factory=list)
    permissions: Dict[str, Any] = field(default_factory=dict)
    background: List[Dict[str, Any]] = field(default_factory=list)
    raw_log_path: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "plan_mode": dict(self.plan_mode),
            "tasks": list(self.tasks),
            "permissions": dict(self.permissions),
            "background": list(self.background),
            "raw_log_path": self.raw_log_path,
        }

    def protected_keys(self) -> List[str]:
        return list(NEVER_COMPACT)


def would_touch_protected(compaction: Dict[str, Any],
                          state: ProtectedState) -> List[str]:
    """压缩动作是否碰到了受保护的状态。

    compaction 例：{"touched": ["plan_mode_state"], ...}
    返回被触碰的键列表（空 = 安全）。
    """
    touched = set(compaction.get("touched") or [])
    return sorted(touched & set(NEVER_COMPACT))
