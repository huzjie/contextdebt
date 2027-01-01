"""极简 YAML 子集（frontmatter 用）。

只支持 SKILL.md / 配置文件实际需要的那一小块：

    name: hello
    version: 1.0.0
    tags: [a, b]
    steps:
      - action: goto
        target: https://example.com
        selectors:
          - css: "#q"
            priority: 10

解析规则写死在注释里，避免用第三方库。
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ..contract.errors import ParseError

_BOOL_TRUE = ("true", "yes", "on", "1")
_BOOL_FALSE = ("false", "no", "off", "0")


def _coerce(value: str) -> Any:
    s = value.strip()
    if s == "":
        return ""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    low = s.lower()
    if low in _BOOL_TRUE:
        return True
    if low in _BOOL_FALSE:
        return False
    if low in ("null", "none", "~"):
        return None
    try:
        if s.lstrip("-").isdigit():
            return int(s)
    except ValueError:
        pass
    return s


def _split_inline_list(value: str) -> List[str]:
    inner = value.strip()
    if not (inner.startswith("[") and inner.endswith("]")):
        raise ParseError("不是行内列表: %s" % value)
    inner = inner[1:-1].strip()
    if not inner:
        return []
    return [p.strip() for p in inner.split(",")]


def _strip_comment(line: str) -> str:
    out = []
    quote = ""
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out).rstrip()


def parse(text: str) -> Any:
    """解析 YAML 子集。返回 dict / list / 标量。"""
    lines = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        lines.append((len(raw) - len(raw.lstrip(" ")), _strip_comment(raw).rstrip()))
    if not lines:
        return {}
    value, i = _parse_block(lines, 0, lines[0][0])
    if i != len(lines):
        raise ParseError("解析在行 %d 提前结束" % (i + 1))
    return value


def _parse_block(lines: List[Tuple[int, str]], i: int, indent: int) -> Tuple[Any, int]:
    if i >= len(lines):
        return {}, i
    if lines[i][1].lstrip().startswith("- "):
        return _parse_list(lines, i, indent)
    return _parse_map(lines, i, indent)


def _parse_list(lines: List[Tuple[int, str]], i: int, indent: int) -> Tuple[List[Any], int]:
    out: List[Any] = []
    while i < len(lines) and lines[i][0] == indent and lines[i][1].lstrip().startswith("- "):
        body = lines[i][1].lstrip()[2:].strip()
        i += 1
        if body == "":
            child, i = _parse_block(lines, i, indent + 2)
            out.append(child)
            continue
        if ":" in body and not body.startswith(("'", '"')):
            # 列表项本身是 mapping：`- key: value` + 同缩进续行
            item: Dict[str, Any] = {}
            key, _, rest = body.partition(":")
            item[key.strip()] = _coerce(rest) if rest.strip() else None
            while i < len(lines) and lines[i][0] >= indent + 2:
                ci, cl = lines[i]
                if cl.lstrip().startswith("- "):
                    break
                k, _, v = cl.partition(":")
                k = k.strip()
                if not k or " " in k:
                    break
                if v.strip():
                    item[k] = _coerce(v)
                else:
                    child, i = _parse_block(lines, i + 1, ci + 2)
                    item[k] = child
                    continue
                i += 1
            if i < len(lines) and lines[i][0] >= indent + 2 and ":" in lines[i][1]:
                pass
            out.append(item)
            continue
        if body.startswith("[") and body.endswith("]"):
            out.append([_coerce(x) for x in _split_inline_list(body)])
            continue
        out.append(_coerce(body))
    return out, i


def _parse_map(lines: List[Tuple[int, str]], i: int, indent: int) -> Tuple[Dict[str, Any], int]:
    out: Dict[str, Any] = {}
    while i < len(lines) and lines[i][0] == indent:
        line = lines[i][1]
        if line.lstrip().startswith("- "):
            break
        if ":" not in line:
            raise ParseError("第 %d 行缺少冒号: %r" % (i + 1, line))
        key, _, rest = line.partition(":")
        key = key.strip()
        rest = rest.strip()
        i += 1
        if rest == "":
            child, i = _parse_block(lines, i, indent + 2) if i < len(lines) and lines[i][0] > indent else ({}, i)
            out[key] = child
        elif rest.startswith("[") and rest.endswith("]"):
            out[key] = [_coerce(x) for x in _split_inline_list(rest)]
        else:
            out[key] = _coerce(rest)
    return out, i


def split_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """把 `---` 包围的 frontmatter 与正文拆开。"""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise ParseError("frontmatter 没有闭合的 ---")
    head = "".join(lines[1:end])
    body = "".join(lines[end + 1:])
    return parse(head), body
