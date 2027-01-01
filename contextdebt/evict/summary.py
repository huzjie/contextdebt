"""evict.summary —— 摘要块：四节结构 + 绝不压缩清单。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..contract.tokens import estimate

# 压缩「绝不触碰」的状态（写进 ADR）：这些活在 AgentState 的其他字段里，
# 不参与对话压缩。摘要通路对它们透明 —— 压缩误伤它们是最常见的 bug。
NEVER_COMPACT = (
    "plan_mode_state",
    "todo_write_tasks",
    "permission_rules",
    "background_subtasks",
    "raw_session_log",
)


@dataclass
class SummaryBlock:
    intent: List[str] = field(default_factory=list)
    summary: List[str] = field(default_factory=list)
    artifacts: List[str] = field(default_factory=list)
    next_steps: List[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        parts = []
        parts.append("SESSION INTENT:\n" + "\n".join("- " + s for s in (self.intent or ["（无）"])))
        parts.append("SUMMARY:\n" + "\n".join("- " + s for s in (self.summary or ["（无）"])))
        parts.append("ARTIFACTS:\n" + "\n".join("- " + s for s in (self.artifacts or ["（无）"])))
        parts.append("NEXT STEPS:\n" + "\n".join("- " + s for s in (self.next_steps or ["（无）"])))
        return "\n\n".join(parts)

    @property
    def tokens(self) -> int:
        return estimate(self.text)

    def as_dict(self) -> Dict[str, Any]:
        return {"intent": list(self.intent), "summary": list(self.summary),
                "artifacts": list(self.artifacts),
                "next_steps": list(self.next_steps),
                "tokens": self.tokens}


def _line(it: Any) -> str:
    if isinstance(it, dict):
        kind = str(it.get("kind", "note"))
        text = str(it.get("text", "")).strip()
    else:
        kind = str(getattr(it, "kind", "note") or "note")
        text = str(getattr(it, "text", "") or "").strip()
    text = " ".join(text.split())
    if len(text) > 120:
        text = text[:117] + "…"
    return "[%s] %s" % (kind, text) if text else "[%s]" % kind


def build_summary(by_section: Dict[str, List[Any]],
                  target: Optional[int] = None) -> SummaryBlock:
    """按四节构造摘要块；target 给定时按 token 上限截断尾部。"""
    sb = SummaryBlock(
        intent=[_line(x) for x in by_section.get("intent", [])],
        summary=[_line(x) for x in by_section.get("summary", [])],
        artifacts=[_line(x) for x in by_section.get("artifacts", [])],
        next_steps=[_line(x) for x in by_section.get("next_steps", [])],
    )
    if target and target > 0:
        # 按节从后往前截，直到 tokens <= target 或全空。
        # 注意：小节标题与占位符本身有固定开销（约 20 token），
        # 这里保证的是「尽量压到 target」，压到底若仍超则保持最小形态。
        for field in ("next_steps", "artifacts", "summary", "intent"):
            while getattr(sb, field) and sb.tokens > target:
                getattr(sb, field).pop()
    return sb
