"""select.selector —— 相关性选择（BM25 风格打分 + MMR 去冗）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from ..contract.text import fold, normalize_for_detect
from ..ranklib import jaccard

_CJK_RANGES = ((0x4E00, 0x9FFF), (0x3400, 0x4DBF))


def _is_cjk(ch: str) -> bool:
    c = ord(ch)
    return any(lo <= c <= hi for lo, hi in _CJK_RANGES)


def _bigrams(text: str) -> set:
    """字符 2-gram（用于 MMR 去冗的相似度；中文按字更接近语义）。"""
    t = " ".join((text or "").split())
    if len(t) < 2:
        return set(t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def _terms(text: str) -> List[str]:
    """把文本切成打分用的词元：CJK 单字 + ASCII 词（小写）。"""
    t = normalize_for_detect(text or "").lower()
    out: List[str] = []
    buf = []
    for ch in t:
        if _is_cjk(ch):
            if buf:
                out.append("".join(buf)); buf = []
            out.append(ch)
        elif ch.isalnum():
            buf.append(ch)
        else:
            if buf:
                out.append("".join(buf)); buf = []
    if buf:
        out.append("".join(buf))
    return out


@dataclass
class Selected:
    item: Any
    score: float
    reason: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"id": getattr(self.item, "id", self.item),
                "score": round(self.score, 6), "reason": self.reason}


class Selector:
    """打分 + MMR 去冗 + 预算。"""

    def __init__(self, *, lambda_mmr: float = 0.7, budget: int = 0) -> None:
        self.lambda_mmr = lambda_mmr
        self.budget = budget

    def score(self, query: str, text: str) -> float:
        q = _terms(query)
        if not q:
            return 0.0
        t = _terms(text)
        if not t:
            return 0.0
        qt = set(q)
        tt = set(t)
        hit = qt & tt
        if not hit:
            return 0.0
        return len(hit) / max(1, len(qt)) + 0.15 * (len(hit) / max(1, len(tt)))

    def mmr(self, query: str, items: Sequence[Any],
            k: int = 5, texts: Optional[Sequence[str]] = None) -> List[Selected]:
        """MMR：λ × 相关性 − (1−λ) × 与已选的最大相似度。"""
        ts = list(texts) if texts is not None else [str(getattr(i, "text", i)) for i in items]
        scores = [self.score(query, t) for i, t in zip(items, ts)]
        selected: List[int] = []
        out: List[Selected] = []
        # MMR 的「已选最大相似度」用集合维护，而不是对 selected 里每个下标
        # 重新算 Jaccard。第一版写的是 `max(jaccard(set(_terms(ts[idx])),
        # set(_terms(ts[s]))) for s in selected)`——s 是「第几个被选中」，
        # 不是「第几条原文」，于是 _terms(ts[s]) 拿的是错误条目，去重不生效
        # （两条一模一样的文本能被同时选中）。改为先算好 max_sim。
        max_sim: Dict[int, float] = {}
        while len(out) < k and len(selected) < len(items):
            best, best_v = None, -1e9
            for idx in range(len(items)):
                if idx in selected:
                    continue
                rel = scores[idx]
                div = max_sim.get(idx, 0.0)
                # 相关性必须先归一化到 [0,1] 再用 MMR 公式：
                # score 的原始值可以 >1（命中率 + 0.15 覆盖加成）。
                # 第一版直接拿原始分代入，rel=1.15 时哪怕是完全重复项
                # （div=1）仍算 0.7×1.15−0.3×1=0.505 > 无关项 0.7×0=0，
                # 结果仍会选重复项 —— 去重形同虚设。归一化后重复项
                # 0.7×1−0.3×1=0.4、无关项 0.7×0=0，去重才真正生效。
                rel = min(1.0, max(0.0, rel))
                v = self.lambda_mmr * rel - (1 - self.lambda_mmr) * div
                if v > best_v:
                    best, best_v = idx, v
            if best is None:
                break
            selected.append(best)
            out.append(Selected(items[best], scores[best],
                               "mmr λ=%.2f" % self.lambda_mmr))
            for idx in range(len(items)):
                if idx in selected:
                    continue
                sim = jaccard(_bigrams(ts[best]), _bigrams(ts[idx]))
                if sim > max_sim.get(idx, 0.0):
                    max_sim[idx] = sim
        return out


def select_items(query: str, items: Sequence[Any], k: int = 5,
                 *, lambda_mmr: float = 0.7,
                 texts: Optional[Sequence[str]] = None) -> List[Selected]:
    return Selector(lambda_mmr=lambda_mmr).mmr(query, items, k, texts)
