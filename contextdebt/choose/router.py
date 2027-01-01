"""技能路由：按自然语言意图选一个技能（确定性，零模型调用）。

打分是多通道的：
  * 命名词（技能名 / slug）
  * 标签（tags）
  * 步骤动作（actions）
  * 摘要词（summary）
  * 关键词表（skills[].keywords）

冲突时用确定性 tie-break（-score, name），保证同样输入同样路由结果。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from ..compile.gate import Plan
from ..contract.text import fold

_CJK = re.compile(r"[\u4e00-\u9fff]")


@dataclass(frozen=True)
class RouteHit:
    name: str
    score: float
    reasons: Tuple[str, ...]

    def as_dict(self) -> dict:
        return {"name": self.name, "score": round(self.score, 4),
                "reasons": list(self.reasons)}


def _tokens(text: str) -> List[str]:
    t = fold(text)
    out = [w for w in re.split(r"[^0-9a-z\u4e00-\u9fff]+", t) if w]
    # 中文：单字 + bigram 都留，权重不同由通道决定。
    # CJK run 要在**连续区间**上取 bigram —— 用 _CJK.findall 会把整句
    # 的汉字拼成一个假串（"今天天气" 和 "搜索" 的 bigram 全错）。
    for run in re.findall(r"[\u4e00-\u9fff]+", t):
        for ch in run:
            out.append(ch)
        for i in range(len(run) - 1):
            out.append(run[i] + run[i + 1])
    return out


def score(plan: Plan, query: str) -> RouteHit:
    q = fold(query)
    toks = set(_tokens(query))
    reasons: List[str] = []
    s = 0.0
    name = fold(plan.skill.name)
    if name and name in q:
        s += 5.0
        reasons.append("技能名命中")
    for tag in plan.skill.tags:
        if fold(tag) in q:
            s += 2.0
            reasons.append("标签:%s" % tag)
    for act in plan.skill.actions:
        if fold(act) in q:
            s += 1.5
            reasons.append("动作:%s" % act)
    summ = fold(plan.skill.summary)
    hit = sum(1 for t in toks if len(t) > 1 and t in summ)
    if hit:
        s += min(3.0, hit * 0.5)
        reasons.append("摘要词命中 %d" % hit)
    # 短词召回通道：中文没有分词，整句是一个 run（"我想搜索一下"）。
    # 直接拿 run 去比永远中不了 —— 要拿「滑窗子串」去比摘要：
    # 摘要里出现的任意 2-gram（如 "搜索"）若也在 query 里，就算命中一次。
    # 权重 1.2，低于标签（2.0）与关键词（2.5），只做召回兜底。
    if summ:
        best = 0
        for i in range(len(summ) - 1):
            if summ[i:i + 2] in q:
                best += 1
        if best:
            s += min(2.4, 1.2 * best)
            reasons.append("摘要片语命中 %d" % best)
    # 关键词表
    kw = getattr(plan.skill, "keywords", ()) or ()
    for k in kw:
        if fold(k) in q:
            s += 2.5
            reasons.append("关键词:%s" % k)
    return RouteHit(plan.skill.name, s, tuple(reasons[:6]))


def route(plans: Sequence[Plan], query: str,
          threshold: float = 1.0) -> Tuple[RouteHit, List[RouteHit]]:
    hits = [score(p, query) for p in plans]
    hits.sort(key=lambda h: (-h.score, h.name))
    if not hits:
        return RouteHit("", 0.0, ("无技能可用",)), []
    top = hits[0]
    if top.score < threshold:
        return RouteHit("", 0.0, ("低于阈值 %.1f" % threshold,)), hits
    return top, hits
