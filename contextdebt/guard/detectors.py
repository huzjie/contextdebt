"""检测器：只识别，不拍板。

三类输入：
  1. 页面/结果文本（间接注入）
  2. 技能步骤（动作风险）
  3. 作用域/URL（越权）
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

from . import rules as rulebook
from .normalize import detect_view, is_obfuscated

_COMPILED = [(r, re.compile(r.pattern, r.flags)) for r in rulebook.RULES]


@dataclass
class Finding:
    rule_id: str
    family: str
    severity: int
    verdict: str
    detail: str
    excerpt: str = ""


def _mk(rule, detail: str, excerpt: str = "") -> Finding:
    return Finding(rule.id, rule.family, rule.severity, rule.verdict,
                   detail or rule.description, excerpt[:160])


def scan_text(text: str, *, families=None) -> List[Finding]:
    """扫描文本（页面内容 / 搜索结果 / 工具返回）。"""
    view = detect_view(text)
    out: List[Finding] = []
    if not view:
        return out
    for rule, rx in _COMPILED:
        if families and rule.family not in families:
            continue
        m = rx.search(view)
        if m:
            out.append(_mk(rule, rule.description, m.group(0)))
    if is_obfuscated(text):
        out.append(Finding("INJ-08", "injection", 2, "ask",
                           "检测到零宽字符（疑似混淆）", ""))
    return out


def scan_action(action: str) -> List[Finding]:
    """按动作名匹配风险族。"""
    out: List[Finding] = []
    for rule, rx in _COMPILED:
        if rule.family != "action":
            continue
        if rx.search(action or ""):
            out.append(_mk(rule, rule.description, action))
    return out


def scan_url(url: str) -> List[Finding]:
    out: List[Finding] = []
    for rule, rx in _COMPILED:
        if rule.family not in ("policy", "injection"):
            continue
        if rx.search(url or ""):
            out.append(_mk(rule, rule.description, url))
    return out


def scan_step(step) -> List[Finding]:
    """一个步骤的全部发现。"""
    out: List[Finding] = []
    out.extend(scan_action(step.action))
    if step.target:
        out.extend(scan_url(step.target))
    if step.value:
        out.extend(scan_text(step.value))
    if step.description:
        out.extend(scan_text(step.description))
    if step.destructive:
        out.append(Finding("DST-00", "destructive", 4, "deny",
                           "步骤被显式标记为破坏性", step.action))
    return out


def pick_testids(text: str) -> List[str]:
    """从页面文本里找 data-testid 线索（自愈链用）。"""
    return re.findall(r"data-testid=[\"']([A-Za-z0-9_\-]+)[\"']", text or "")


def url_host(url: str) -> Optional[str]:
    m = re.match(r"(?i)^https?://([^/?#:]+)", url or "")
    return m.group(1).lower() if m else None
