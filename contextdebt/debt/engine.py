"""debt.engine —— 上下文债的打分与压缩裁决引擎。

债分（debt_score）越大越该被保留：
    base      kind 的权重（system 3.0 / user 2.0 / summary 1.6 / memory 1.4 ...）
    access    访问次数越多越保值（log 压缩，防热门条目独大）
    recency   最近访问时间越新越保值（半衰期衰减）
    pin       钉住条目 + 1000（永远排在逐出队列之后）
    poison    注入嫌疑条目 **-10**（不可信来源先处理，但也不能直接抹掉）
    expired   过期条目 -5（退休）

裁决（四值，与守卫共用同一套语义）：
    allow  预算内，无需动作
    ask    需要压缩，但可以按分数逐出（由调用方执行）
    deny   预算被钉住条目占满 → 逐出谁都不行，必须改调用方
    error  引擎自己坏了（异常不能当成 deny）
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..contract.verdict import ALLOW, ASK, DENY, ERROR, Decision, combine
from ..ranklib import decay
from .model import DebtItem, DebtReport, DebtScope


@dataclass
class CompactionPlan:
    """一次压缩计划：要逐出谁、逐出多少 token、压缩后还剩多少。"""

    keep: List[DebtItem] = field(default_factory=list)
    evict: List[DebtItem] = field(default_factory=list)
    tokens_before: int = 0
    tokens_after: int = 0
    verdict: str = ALLOW
    reasons: List[str] = field(default_factory=list)

    @property
    def reclaimed(self) -> int:
        return max(0, self.tokens_before - self.tokens_after)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "keep": [i.id for i in self.keep],
            "evict": [i.id for i in self.evict],
            "tokens_before": self.tokens_before,
            "tokens_after": self.tokens_after,
            "reclaimed": self.reclaimed,
            "verdict": self.verdict,
            "reasons": list(self.reasons),
        }


def debt_score(item: DebtItem, now: float, scope: DebtScope) -> float:
    """债分（越大越该保留）。纯函数，可独立测试。"""
    base = scope.weight_of(item)
    acc = math.log1p(max(0, item.access_count)) if item.access_count else 0.0
    age = max(0.0, now - (item.atime or item.created_at))
    rec = decay(age, scope.half_life) if scope.half_life > 0 else 1.0
    s = 0.0
    if item.pin:
        s += 1000.0
    s += base + 0.35 * acc + 0.6 * rec
    if item.poison:
        s -= 10.0
    if item.expires and now > item.expires:
        s -= 5.0
    return round(s, 6)


def _stable_sort_key(item: DebtItem, score: float) -> Tuple[float, int, str]:
    # 同分时：先逐出 seq 更大的（更晚进来的先走），再按 id 字典序。
    return (-score, item.seq, item.id)


def _over_budget(live: List[DebtItem], scope: DebtScope) -> bool:
    return scope.budget > 0 and sum(i.tokens for i in live) > scope.budget


def decide_compaction(live: List[DebtItem], now: float,
                      scope: DebtScope) -> CompactionPlan:
    """计算压缩计划（纯计算，不改条目）。"""
    tokens_before = sum(i.tokens for i in live)
    plan = CompactionPlan(tokens_before=tokens_before, tokens_after=tokens_before)
    if not _over_budget(live, scope):
        plan.keep = list(live)
        plan.verdict = ALLOW
        return plan

    scores = {i.id: debt_score(i, now, scope) for i in live}
    evictable = [i for i in live if i.is_evictable and not i.pin]
    pinned = [i for i in live if i.pin]
    pinned_tokens = sum(i.tokens for i in pinned)

    # 钉住的条目已经超预算 → 谁来都救不了：deny
    if scope.budget > 0 and pinned_tokens >= scope.budget:
        plan.keep = list(live)
        plan.verdict = DENY
        plan.reasons.append(
            "预算被钉住条目占满（pinned %d / budget %d），无可逐出项"
            % (pinned_tokens, scope.budget))
        return plan

    # 需要逐出的 token 数
    need = tokens_before - scope.budget
    # 按分数升序逐出（分低的先走）
    ranked = sorted(evictable, key=lambda i: _stable_sort_key(i, scores[i.id]))
    # max_evict_ratio：最多只能逐出可逐出条目的这一比例
    max_evict_tokens = int(sum(i.tokens for i in evictable) * scope.max_evict_ratio)
    evict: List[DebtItem] = []
    freed = 0
    for it in ranked:
        if freed >= need:
            break
        if max_evict_tokens > 0 and freed + it.tokens > max_evict_tokens:
            # 加上这一条会突破比例上限：不逐出它（跳过，试更小的条目）
            continue
        evict.append(it)
        freed += it.tokens

    if freed < need:
        # 可逐出的都不够 → 仍 deny（需求无法在政策内满足）
        plan.keep = list(live)
        plan.verdict = DENY
        plan.reasons.append(
            "可逐出项不足：需 %d，最多只能逐出 %d" % (need, freed))
        return plan

    evicted_ids = {i.id for i in evict}
    plan.evict = evict
    plan.keep = [i for i in live if i.id not in evicted_ids]
    plan.tokens_after = tokens_before - freed
    plan.verdict = ASK
    plan.reasons.append("需压缩 %d token，逐出 %d 条共 %d token" % (need, len(evict), freed))
    return plan


class DebtEngine:
    """债引擎：打分、裁决、执行（配合 DebtStore 做时间旅行）。"""

    def __init__(self, scope: Optional[DebtScope] = None) -> None:
        self.scope = scope or DebtScope()

    # ---- 打分 ----

    def score(self, item: DebtItem, now: float) -> float:
        return debt_score(item, now, self.scope)

    def scores(self, live: List[DebtItem], now: float) -> Dict[str, float]:
        return {i.id: self.score(i, now) for i in live}

    # ---- 裁决 ----

    def decide(self, live: List[DebtItem], now: float) -> Decision:
        try:
            plan = decide_compaction(live, now, self.scope)
            return Decision(plan.verdict, tuple(plan.reasons), "DEBT", "")
        except Exception as exc:  # pragma: no cover - 防御性
            return Decision(ERROR, ("债引擎异常: %s" % exc,), "DEBT", "")

    def report(self, live: List[DebtItem], now: float) -> DebtReport:
        plan = decide_compaction(live, now, self.scope)
        return DebtReport(
            scope=self.scope, now=now,
            scores=self.scores(live, now),
            kept=list(plan.keep), evicted=list(plan.evict),
            verdict=plan.verdict, reasons=list(plan.reasons),
            tokens_before=plan.tokens_before, tokens_after=plan.tokens_after,
        )

    def plan(self, live: List[DebtItem], now: float) -> CompactionPlan:
        return decide_compaction(live, now, self.scope)

    # ---- 逐出执行（可回滚）----

    def apply(self, store, now: float) -> DebtReport:
        """对 store 执行压缩：返回报告，并把逐出写进操作日志。

        注意：只写逐出 op（不删数据），因此可以 revive 回滚。
        """
        live = store.live()
        rep = self.report(live, now)
        for it in rep.evicted:
            store.evict(it.id)
        return rep

    def revive(self, store, ids) -> int:
        n = 0
        for i in ids:
            if store.revive(i) is not None:
                n += 1
        return n
