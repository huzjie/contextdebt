"""evict.compress —— 对话摘要压缩。

四道防线的第 1 道：把对话**前缀**（保留尾部 N 条原文）压成结构化摘要，
回写为 [summary] + [recent tail]。摘要分四节：

    SESSION INTENT  会话意图
    SUMMARY         发生过什么（事实）
    ARTIFACTS       产出物 / 关键引用
    NEXT STEPS      接下来要做的

为什么保留尾部原文：最近的消息通常承载「当前任务在做什么」，
摘要成一行字会丢细节；而更早的对话多数可以接受有损压缩。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .summary import SummaryBlock, build_summary

_SECTION_FIELDS = ("intent", "summary", "artifacts", "next_steps")


@dataclass
class CompressResult:
    summary: SummaryBlock
    kept: List[Any] = field(default_factory=list)
    dropped: List[Any] = field(default_factory=list)
    tokens_before: int = 0
    tokens_after: int = 0

    @property
    def reclaimed(self) -> int:
        return max(0, self.tokens_before - self.tokens_after)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary.as_dict(),
            "kept": len(self.kept), "dropped": len(self.dropped),
            "tokens_before": self.tokens_before,
            "tokens_after": self.tokens_after,
            "reclaimed": self.reclaimed,
        }


def _item_attr(it: Any, name: str, default: Any = None) -> Any:
    if isinstance(it, dict):
        return it.get(name, default)
    return getattr(it, name, default)


def summarize_item(it: Any) -> Dict[str, Any]:
    """把一条消息抽成摘要素材（不依赖 LLM：确定性规则）。"""
    kind = str(_item_attr(it, "kind", "note") or "note")
    text = str(_item_attr(it, "text", "") or "")
    tokens = int(_item_attr(it, "tokens", 0) or 0)
    iid = str(_item_attr(it, "id", "") or "")
    return {"id": iid, "kind": kind, "text": text.strip(),
            "tokens": tokens, "tools": []}


def assign_sync(prefix_items: List[Any]) -> Dict[str, List[Any]]:
    """把前缀条目按角色归到四节（确定性规则，不用模型）。"""
    out: Dict[str, List[Any]] = {k: [] for k in _SECTION_FIELDS}
    for it in prefix_items or []:
        k = str(_item_attr(it, "kind", "") or "")
        if k in ("user", "system"):
            out["intent"].append(it)
        elif k in ("assistant", "tool"):
            out["summary"].append(it)
        elif k in ("summary",):
            out["artifacts"].append(it)
        elif k in ("memory",):
            out["artifacts"].append(it)
        else:
            out["next_steps"].append(it)
    return out


def compress_prefix(items: List[Any], *, keep_tail: int = 10,
                    summary_target: Optional[int] = None) -> CompressResult:
    """把前 len(items)-keep_tail 条压成一条摘要，保留尾部原文。

    items 可为 DebtItem / dict，只需有 kind/text/tokens/id 字段。
    """
    items = list(items or [])
    tail_n = max(0, int(keep_tail))
    if tail_n >= len(items):
        return CompressResult(summary=build_summary({}, target=summary_target),
                              kept=list(items), dropped=[], tokens_before=0,
                              tokens_after=0)
    prefix = items[:len(items) - tail_n]
    tail = items[len(items) - tail_n:]
    res = assign_sync(prefix)
    sb = build_summary(res, target=summary_target)
    before = sum(int(_item_attr(i, "tokens", 0) or 0) for i in prefix)
    after = sb.tokens
    return CompressResult(summary=sb, kept=tail, dropped=prefix,
                          tokens_before=before, tokens_after=after)
