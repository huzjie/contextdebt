"""ranklib —— 纯数值工具层（零依赖）。

为什么单独一层：各种打分（信噪比、有效 token 占比、前缀稳定性、
衰减权重、BM25）都在多个子系统复用；放在 contract 里会让「模型层」
背上一堆统计函数，放在各子系统又会各写一份、各算各的数。
独立成层，所有子系统引用同一份实现。
"""

from .stats import (
    bm25,
    cdf,
    decay,
    gini,
    jaccard,
    lcs_ratio,
    mean,
    normalize01,
    pearson,
    quantile,
    shannon_entropy,
    std,
    weighted_mean,
)
from .rank import cutoff, rank_items, top_k

__all__ = [
    "bm25", "cdf", "cutoff", "decay", "gini", "jaccard", "lcs_ratio",
    "mean", "normalize01", "pearson", "quantile", "shannon_entropy",
    "std", "weighted_mean", "rank_items", "top_k",
]
