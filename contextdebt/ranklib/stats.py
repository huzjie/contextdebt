"""ranklib.stats —— 纯函数统计工具（零依赖，只依赖 math）。"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence


def mean(values: Sequence[float]) -> float:
    vs = [v for v in values if v is not None]
    if not vs:
        return 0.0
    return sum(vs) / len(vs)


def std(values: Sequence[float]) -> float:
    vs = [v for v in values if v is not None]
    if len(vs) < 2:
        return 0.0
    m = mean(vs)
    return math.sqrt(sum((v - m) ** 2 for v in vs) / len(vs))


def quantile(values: Sequence[float], q: float) -> float:
    """最近邻分位数（不插值），q in [0,1]。"""
    vs = sorted(v for v in values if v is not None)
    if not vs:
        return 0.0
    if q <= 0:
        return vs[0]
    if q >= 1:
        return vs[-1]
    idx = int(round(q * (len(vs) - 1)))
    return vs[max(0, min(len(vs) - 1, idx))]


def normalize01(values: Sequence[float]) -> List[float]:
    """min-max 归一化到 [0,1]；全等时全部返回 0.5。"""
    vs = list(values)
    if not vs:
        return []
    lo, hi = min(vs), max(vs)
    if hi - lo < 1e-12:
        return [0.5 for _ in vs]
    return [(v - lo) / (hi - lo) for v in vs]


def shannon_entropy(counts: Dict[str, int]) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    h = 0.0
    for c in counts.values():
        if c > 0:
            p = c / total
            h -= p * math.log2(p)
    return h


def gini(values: Sequence[float]) -> float:
    """基尼系数（0=完全平均，1=完全集中）。空或全零返回 0。"""
    vs = sorted(max(0.0, float(v)) for v in values)
    n = len(vs)
    if n == 0:
        return 0.0
    total = sum(vs)
    if total <= 0:
        return 0.0
    acc = 0.0
    for i, v in enumerate(vs, 1):
        acc += i * v
    return (2 * acc) / (n * total) - (n + 1) / n


def decay(age: float, half_life: float) -> float:
    """指数衰减权重：age 个时间单位后剩余权重。

    half_life <= 0 视为「不衰减」（返回 1.0）。age < 0 按 0 处理。
    """
    if half_life <= 0:
        return 1.0
    a = max(0.0, float(age))
    return math.pow(0.5, a / half_life)


def pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = min(len(xs), len(ys))
    if n < 2:
        return 0.0
    xs = list(xs[:n])
    ys = list(ys[:n])
    mx, my = mean(xs), mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx < 1e-12 or dy < 1e-12:
        return 0.0
    return num / (dx * dy)


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    union = sa | sb
    if not union:
        return 0.0
    return len(sa & sb) / len(union)


def lcs_ratio(a: str, b: str) -> float:
    """最长公共子序列占较短串的比例（O(nm)，只用于短文本）。"""
    if not a or not b:
        return 0.0
    n, m = len(a), len(b)
    if n * m > 250000:
        # 太长时退化为字符集重合度，避免平方复杂度
        return len(set(a) & set(b)) / max(1, len(set(a) | set(b)))
    dp = [0] * (m + 1)
    for i in range(1, n + 1):
        prev = 0
        ca = a[i - 1]
        for j in range(1, m + 1):
            tmp = dp[j]
            if ca == b[j - 1]:
                dp[j] = prev + 1
            elif dp[j - 1] > dp[j]:
                dp[j] = dp[j - 1]
            prev = tmp
    return dp[m] / min(n, m)


def weighted_mean(values: Sequence[float], weights: Sequence[float]) -> float:
    n = min(len(values), len(weights))
    if n == 0:
        return 0.0
    tw = sum(weights[:n])
    if tw <= 0:
        return 0.0
    return sum(v * w for v, w in zip(values[:n], weights[:n])) / tw


def cdf(value: float, samples: Sequence[float]) -> float:
    """经验 CDF：value 在样本中的分位（0..1）。"""
    vs = [v for v in samples if v is not None]
    if not vs:
        return 0.0
    below = sum(1 for v in vs if v <= value)
    return below / len(vs)


def bm25(query_terms: Sequence[str], doc_terms: Sequence[str], *,
         corpus_size: int = 1, avg_len: float = 1.0,
         df: Optional[Dict[str, int]] = None,
         k1: float = 1.5, b: float = 0.75) -> float:
    """极简 BM25 打分。df 给定时按语料统计算 idf，否则 idf=1。"""
    dl = max(1, len(doc_terms))
    avg = max(1e-6, avg_len)
    tf: Dict[str, int] = {}
    for t in doc_terms:
        tf[t] = tf.get(t, 0) + 1
    score = 0.0
    for q in query_terms:
        f = tf.get(q, 0)
        if f <= 0:
            continue
        if df is not None:
            n_q = max(0, df.get(q, 0))
            idf = math.log(1.0 + (corpus_size - n_q + 0.5) / (n_q + 0.5))
        else:
            idf = 1.0
        denom = f + k1 * (1 - b + b * dl / avg)
        score += idf * (f * (k1 + 1)) / denom
    return score
