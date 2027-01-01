"""metrics.pps —— 静态前缀稳定性（Prefix Stability → KV Cache 命中）。

原理（写进 ADR）：
  KV cache 是按 token 前缀命中的：两版上下文从第 1 个 token 起有多少
  一样，缓存就能命中多少。改一个靠后的字段只丢后缀，但把工具 schema
  挪了位置、或把时间戳/随机 id 写进开头，会把整条前缀作废。

  这里用「最长公共前缀」的 token 占比估算：PPS = LCP(a, b) / min(len(a), len(b))。
  两个输入可以是 token 串（list[str]）或文本（按字符近似）。
"""

from __future__ import annotations

from typing import Any, Dict, Sequence

from ..contract.tokens import estimate


def _to_seq(x) -> Sequence[str]:
    if x is None:
        return []
    if isinstance(x, str):
        # 逐字符；token 粒度在测试里用 list 传入更准
        return list(x)
    return [t for t in x]


def prefix_stability(a, b) -> float:
    """返回 [0,1]：最长公共前缀占总长度的比例。"""
    sa, sb = _to_seq(a), _to_seq(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    n = min(len(sa), len(sb), max(len(sa), len(sb)))
    lcp = 0
    for i in range(n):
        if sa[i] == sb[i]:
            lcp += 1
        else:
            break
    denom = max(1, max(len(sa), len(sb)))
    return round(lcp / denom, 6)


def pps_tokens(a: Sequence[str], b: Sequence[str]) -> float:
    """同 prefix_stability，但输入视为 token 序列（不转字符）。"""
    sa, sb = list(a or []), list(b or [])
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    n = min(len(sa), len(sb))
    lcp = 0
    for i in range(n):
        if sa[i] == sb[i]:
            lcp += 1
        else:
            break
    return round(lcp / max(len(sa), len(sb)), 6)


def pps_report(a, b, *, threshold: float = 0.8) -> Dict[str, Any]:
    pps = prefix_stability(a, b)
    sa = _to_seq(a)
    sb = _to_seq(b)
    lcp = 0
    for i in range(min(len(sa), len(sb))):
        if sa[i] == sb[i]:
            lcp += 1
        else:
            break
    return {
        "pps": pps,
        "threshold": threshold,
        "ok": pps >= threshold,
        "lcp": lcp,
        "a_len": len(sa),
        "b_len": len(sb),
        "tokens_a": estimate("".join(str(t) for t in sa)),
        "tokens_b": estimate("".join(str(t) for t in sb)),
    }
