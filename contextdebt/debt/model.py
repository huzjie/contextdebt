"""debt.model —— 上下文债的数据模型（纯数据，零 IO）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

KINDS = ("system", "user", "assistant", "tool", "summary", "memory", "note")

# 默认权重：系统提示与用户目标是「永不逐出」的债。
DEFAULT_PINNED_KINDS = ("system", "user")
DEFAULT_WEIGHTS: Dict[str, float] = {
    "system": 3.0,
    "user": 2.0,
    "assistant": 1.0,
    "tool": 1.0,
    "summary": 1.6,
    "memory": 1.4,
    "note": 0.8,
}


@dataclass
class DebtItem:
    """一条上下文债。可变（atime / access_count 会变）。

    字段语义：
      id            稳定标识（由调用方给；缺失时由 seq 推出）
      kind          类型（见 KINDS）
      text          原文（进账本与回执，不做归一化）
      tokens        占用 token 数（由调用方/估算给）
      created_at    创建时刻（时间单位由 store 的 clock 决定；测试里是整数）
      atime         最近访问时刻（LRU）
      access_count  被命中次数
      pin           是否钉住（system/user 默认钉住：永不被压缩/丢弃）
      poison        是否来自不可信来源（注入嫌疑）
      expires       过期时刻（0 表示永不过期）
      seq           入队序号
      meta          任意附加信息（源、标签等）

    三个不变量（在 __post_init__ 里强制）：
      1. tokens 不得为负（负值钳为 0）
      2. kind 必须合法（未知 kind 抛 ValueError —— 别默默塞进未知桶）
      3. pin 的条目永远不是 evictable（见 is_evictable）
    """

    kind: str
    text: str = ""
    tokens: int = 0
    id: str = ""
    created_at: float = 0.0
    atime: float = 0.0
    access_count: int = 0
    pin: bool = False
    poison: bool = False
    expires: float = 0.0
    seq: int = 0
    meta: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError("unknown debt kind: %s" % self.kind)
        if self.tokens < 0:
            self.tokens = 0
        if self.access_count < 0:
            self.access_count = 0
        if not self.id:
            self.id = "%s@%d" % (self.kind, self.seq)
        # 系统 / 用户消息默认钉住（永不逐出）
        if self.kind in DEFAULT_PINNED_KINDS and not self.pin:
            self.pin = True

    @property
    def is_evictable(self) -> bool:
        return not self.pin

    def touch(self, now: float) -> None:
        self.atime = now
        self.access_count += 1

    def expired(self, now: float) -> bool:
        return bool(self.expires) and now > self.expires

    def as_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "text": self.text,
            "tokens": self.tokens,
            "created_at": self.created_at,
            "atime": self.atime,
            "access_count": self.access_count,
            "pin": self.pin,
            "poison": self.poison,
            "expires": self.expires,
            "seq": self.seq,
            "meta": dict(self.meta),
        }


@dataclass
class DebtScope:
    """一个「债域」：作用域 + 预算上限 + 加权策略。"""

    name: str = "default"
    budget: int = 0            # token 上限（0=不限）
    weights: Dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    half_life: float = 0.0     # 访问衰减半衰期（0=不衰减）
    max_evict_ratio: float = 1.0  # 可逐出的比例上限
    require_summary_kinds: Tuple[str, ...] = ("summary", "memory")

    def weight_of(self, item: DebtItem) -> float:
        return float(self.weights.get(item.kind, 1.0))

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "budget": self.budget,
            "weights": dict(self.weights),
            "half_life": self.half_life,
            "max_evict_ratio": self.max_evict_ratio,
            "require_summary_kinds": list(self.require_summary_kinds),
        }


@dataclass
class DebtLedger:
    """一次债决算的汇总（可序列化、可进回执）。"""

    scope: str
    total_tokens: int
    evict_tokens: int
    items: int
    pinned_tokens: int = 0
    evicted_ids: List[str] = field(default_factory=list)
    kept_ids: List[str] = field(default_factory=list)
    verdict: str = "allow"
    reasons: List[str] = field(default_factory=list)

    @property
    def utilization(self) -> float:
        if self.total_tokens <= 0:
            return 0.0
        return 1.0 - self.evict_tokens / self.total_tokens

    def as_dict(self) -> Dict[str, Any]:
        return {
            "scope": self.scope,
            "total_tokens": self.total_tokens,
            "evict_tokens": self.evict_tokens,
            "items": self.items,
            "pinned_tokens": self.pinned_tokens,
            "evicted_ids": list(self.evicted_ids),
            "kept_ids": list(self.kept_ids),
            "verdict": self.verdict,
            "reasons": list(self.reasons),
            "utilization": round(self.utilization, 4),
        }


@dataclass
class DebtReport:
    """一次「压缩计划」的最终报告：逐条打分 + 保留/逐出 + 裁决。"""

    scope: DebtScope
    now: float
    scores: Dict[str, float] = field(default_factory=dict)
    kept: List[DebtItem] = field(default_factory=list)
    evicted: List[DebtItem] = field(default_factory=list)
    verdict: str = "allow"
    reasons: List[str] = field(default_factory=list)
    tokens_before: int = 0
    tokens_after: int = 0

    @property
    def reclaimed(self) -> int:
        return max(0, self.tokens_before - self.tokens_after)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "scope": self.scope.name,
            "now": self.now,
            "verdict": self.verdict,
            "reasons": list(self.reasons),
            "tokens_before": self.tokens_before,
            "tokens_after": self.tokens_after,
            "reclaimed": self.reclaimed,
            "kept_ids": [i.id for i in self.kept],
            "evicted_ids": [i.id for i in self.evicted],
            "scores": dict(self.scores),
        }
