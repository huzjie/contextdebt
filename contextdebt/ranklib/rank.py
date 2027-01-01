"""ranklib.rank —— 稳定排序与 top-k。"""

from __future__ import annotations

from typing import Any, Callable, Iterable, List, Sequence, Tuple


def rank_items(items: Iterable[Any], key: Callable[[Any], float],
               *, reverse: bool = True) -> List[Tuple[Any, float]]:
    """按 key 降序（或升序）排名，同分保持输入顺序（稳定）。"""
    scored = [(it, float(key(it))) for it in items]
    indexed = list(enumerate(scored))
    indexed.sort(key=lambda x: (x[1][1], -x[0]), reverse=reverse)
    return [s for _i, s in indexed]


def top_k(items: Iterable[Any], key: Callable[[Any], float], k: int,
          *, reverse: bool = True) -> List[Any]:
    if k <= 0:
        return []
    return [it for it, _s in rank_items(items, key, reverse=reverse)[:k]]


def cutoff(scores: Sequence[float], ratio: float = 0.8) -> int:
    """按分数平方和的 80% 能量截断，返回前 n 项数量（至少 1）。"""
    if not scores:
        return 0
    total = sum(s * s for s in scores)
    if total <= 0:
        return 1
    acc = 0.0
    for i, s in enumerate(scores, 1):
        acc += s * s
        if acc >= total * ratio:
            return i
    return len(scores)
