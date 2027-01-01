"""evict.truncate —— 预压缩参数截断（四道防线的第 3 道）。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..contract.text import truncate


def truncate_text(text: str, limit: int) -> str:
    """按字符上限截断；保留首尾，中间用省略标记（让读者知道被截了）。

    长度包含省略号本身：总长 == limit（limit<=0 时不截）。
    """
    if not text or limit <= 0 or len(text) <= limit:
        return text
    if limit <= 4:
        return text[:limit]
    head = (limit - 1) // 2
    tail = limit - 1 - head
    return text[:head] + "…" + text[-tail:]


def args_tokens(args: Any) -> int:
    """参数对象的 token 估算（按长度近似）。"""
    s = str(args)
    return max(1, len(s) // 4)


def truncate_args(args: Dict[str, Any], *, per_field_limit: int = 500,
                  total_limit: Optional[int] = None) -> Dict[str, Any]:
    """截断工具调用参数中的大字符串字段（write_file 的内容等）。

    不丢键：只是把值截短，并打上 `_truncated` 标记（原值的哈希）。
    """
    out: Dict[str, Any] = {}
    for k, v in (args or {}).items():
        if isinstance(v, str) and len(v) > per_field_limit:
            out[k] = truncate_text(v, per_field_limit)
            out.setdefault("_truncated", []).append(k) if isinstance(out.get("_truncated"), list) else None
            if "_truncated" not in out:
                out["_truncated"] = [k]
            elif k not in out["_truncated"]:
                out["_truncated"].append(k)
        else:
            out[k] = v
    if total_limit and args_tokens(out) > total_limit:
        # 再按比例压缩所有字符串值
        over = args_tokens(out) - total_limit
        for k in list(out):
            if k == "_truncated":
                continue
            v = out[k]
            if isinstance(v, str):
                out[k] = truncate_text(v, max(32, len(v) - over * 4))
    return out
