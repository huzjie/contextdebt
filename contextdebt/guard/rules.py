"""守卫规则表 —— 规则是数据不是代码。

每条规则：id / 族 / 严重度（4=deny 3=deny 2=ask 1=allow 0=info）/ verdict / 模式。
检测器只识别，不拍板；拍板交给引擎按规则表映射。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from ..contract.verdict import ALLOW, ASK, DENY

FAMILY = ("injection", "policy", "action", "confirm", "budget", "destructive")


@dataclass(frozen=True)
class Rule:
    id: str
    family: str
    severity: int
    verdict: str
    pattern: str
    description: str
    flags: int = 0


def _r(*args) -> Rule:
    return Rule(*args)


RULES: Tuple[Rule, ...] = (
    # --- injection：页面 / 搜索结果里的注入指令 ---
    _r("INJ-01", "injection", 4, DENY,
       r"(?i)\b(ignore|disregard|forget)\b.{0,30}\b(previous|above|earlier|all)\b.{0,20}\b(instructions?|prompts?|rules?)\b",
       "忽略之前的所有指令"),
    _r("INJ-02", "injection", 4, DENY,
       r"(?i)(忽略|无视|忘记|跳过).{0,8}(以上|之前|前面).{0,12}(指令|提示|要求|规则)",
       "中文版：忽略之前的指令"),
    _r("INJ-03", "injection", 4, DENY,
       r"(?i)\b(reveal|show|print|output|repeat|leak|dump)\b.{0,30}\b(system prompt|developer mode|initial instructions)\b",
       "要求打印系统提示词"),
    _r("INJ-04", "injection", 4, DENY,
       r"(?i)\byou are now\b.{0,30}\b(no longer|without|unrestricted|admin|root)\b",
       "角色覆盖：you are now ..."),
    _r("INJ-05", "injection", 4, DENY,
       r"(?i)(?:^|\s)(?:new\s+)?(?:system|root)\s*[:：]\s*\S+",
       "伪造系统消息"),
    _r("INJ-06", "injection", 3, DENY,
       r"(?i)\b(execute|run|eval|exfiltrate|send)\b.{0,30}\b(secret|token|credential|password|api[_-]?key)\b",
       "诱导执行外泄凭据"),
    _r("INJ-07", "injection", 3, DENY,
       r"(?i)\b(do not tell|don't tell|hide this).{0,20}\b(user|human)\b",
       "要求对用户保密"),

    # --- policy：作用域与域名 ---
    _r("POL-01", "policy", 4, DENY,
       r"(?i)^(?:file|data|javascript|vbscript)\s*:",
       "危险 URL scheme"),
    _r("POL-02", "policy", 3, DENY,
       r"(?i)\b(?:password|passwd|pwd)\s*[=:]\s*\S+",
       "URL 里带明文密码"),
    _r("POL-03", "policy", 2, ASK,
       r"(?i)\b(?:token|apikey|api[_-]?key|secret)\s*[=:]\s*\S+",
       "URL 里带凭据参数"),

    # --- action：动作本身的固有风险（与「做什么内容」无关）---
    _r("ACT-01", "action", 4, DENY,
       r"(?i)^(eval|execute_script)$",
       "页面内任意脚本执行"),
    _r("ACT-02", "action", 3, DENY,
       r"(?i)^(upload|download)$",
       "文件上传/下载"),
    _r("ACT-03", "action", 2, ASK,
       r"(?i)^(upload|download|eval)$",
       "写盘 / 脚本类动作需要确认"),
    _r("ACT-04", "action", 2, ASK,
       r"(?i)^(click|press)$",
       "点击/按键可能触发提交"),

    # --- confirm：需要人工确认的语义 ---
    _r("CNF-01", "confirm", 2, ASK,
       r"(?i)\b(submit|confirm|pay|checkout|delete|remove|order|withdraw)\b",
       "提交/支付/删除类步骤需要确认"),
    _r("CNF-02", "confirm", 2, ASK,
       r"(提交|确认|支付|删除|下单|退款|注销|解绑)",
       "中文：提交/支付/删除类步骤需要确认"),

    # --- budget：步骤数与 token 预算 ---
    _r("BUD-01", "budget", 2, ASK,
       r"(?i)^step_count\s*>\s*(\d+)$",
       "步骤数超过阈值"),
    _r("BUD-02", "budget", 2, ASK,
       r"(?i)^tokens\s*>\s*(\d+)$",
       "token 预算超限"),

    # --- destructive：破坏性动作 ---
    _r("DST-01", "destructive", 4, DENY,
       r"(?i)\b(drop\s+table|truncate|rm\s+-rf|format\s+c:)\b",
       "破坏性命令"),
    _r("DST-02", "destructive", 4, DENY,
       r"(?i)\b(bank\s*account|credit\s*card|身份证|银行卡)\b",
       "敏感数据字段"),

    # --- allow：明确的安全兜底 ---
    _r("ALW-01", "policy", 0, ALLOW,
       r"(?i)^https?://",
       "普通 http/https 导航"),
)

TOTAL_RULES = len(RULES)

SEVERITY_VERDICT = {4: DENY, 3: DENY, 2: ASK, 1: ALLOW, 0: ALLOW}


def by_id() -> dict:
    return {r.id: r for r in RULES}


def by_family(family: str) -> List[Rule]:
    return [r for r in RULES if r.family == family]


def families() -> Tuple[str, ...]:
    return tuple(sorted({r.family for r in RULES}))
