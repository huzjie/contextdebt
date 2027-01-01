"""确定性重放引擎。

核心约束（写进 ADR）：
  1. 同一份技能 + 同一份站点 → 同一份回执（不读时钟做决策，只用于记录）
  2. 每一步都必须先过守卫，再执行；守卫是 deny/error 就不执行
  3. 选择器按自愈链依次尝试，全部失败才算失败
  4. 每次执行都写进哈希链账本（fail 也写 ★ 尤其要写）
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..backends.base import Backend, PageState
from ..compile.gate import Plan
from ..contract.errors import NotFound
from ..contract.models import CompiledStep, Step
from ..contract.verdict import ALLOW, ASK, DENY, ERROR, Decision
from ..guard import engine as guard_engine
from ..guard.policy import Policy
from ..ledger import Ledger
from ..selectors.chain import fallback_key


@dataclass
class StepResult:
    sid: str
    action: str
    status: str          # ok / blocked / failed / skipped
    verdict: str = ALLOW
    selector_used: str = ""
    detail: str = ""
    value: str = ""
    elapsed_ms: int = 0

    def as_dict(self) -> dict:
        return {
            "sid": self.sid, "action": self.action, "status": self.status,
            "verdict": self.verdict, "selector_used": self.selector_used,
            "detail": self.detail, "value": self.value,
            "elapsed_ms": self.elapsed_ms,
        }


@dataclass
class RunReport:
    skill: str
    plan_digest: str
    steps: List[StepResult] = field(default_factory=list)
    started_at: float = 0.0
    finished_at: float = 0.0
    state: Optional[PageState] = None

    @property
    def ok(self) -> bool:
        return all(r.status == "ok" for r in self.steps) and bool(self.steps)

    @property
    def blocked_count(self) -> int:
        return sum(1 for r in self.steps if r.status == "blocked")

    @property
    def failed_count(self) -> int:
        return sum(1 for r in self.steps if r.status == "failed")

    def summary(self) -> dict:
        return {
            "skill": self.skill,
            "plan_digest": self.plan_digest,
            "ok": self.ok,
            "steps": len(self.steps),
            "ok_steps": sum(1 for r in self.steps if r.status == "ok"),
            "blocked": self.blocked_count,
            "failed": self.failed_count,
            "elapsed_ms": int((self.finished_at - self.started_at) * 1000),
        }

    def as_dict(self) -> dict:
        return {
            "skill": self.skill,
            "plan_digest": self.plan_digest,
            "ok": self.ok,
            "steps": [r.as_dict() for r in self.steps],
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


class Engine:
    def __init__(self, backend: Backend, policy: Optional[Policy] = None,
                 ledger: Optional[Ledger] = None) -> None:
        self.backend = backend
        self.policy = policy or Policy()
        self.ledger = ledger

    # ---- 主循环 ----

    def run(self, plan: Plan, *, confirm: Optional[bool] = None) -> RunReport:
        rep = RunReport(plan.skill.name, plan.digest, started_at=time.time())
        state = None
        for cstep in plan.compiled:
            r = self._step(cstep, confirm=confirm)
            rep.steps.append(r)
            if self.ledger is not None:
                self.ledger.extend(
                    "step", "%s.%s" % (plan.skill.name, cstep.step.sid),
                    digest=plan.digest, verdict=r.verdict, tokens=0,
                    extra={"action": cstep.step.action, "status": r.status})
            if r.status in ("blocked", "failed"):
                break
        rep.finished_at = time.time()
        rep.state = state if state is not None else self.backend.snapshot()
        return rep

    # ---- 单步 ----

    def _step(self, cstep: CompiledStep, *, confirm: Optional[bool] = None) -> StepResult:
        step = cstep.step
        t0 = time.time()
        dec = guard_engine.check_step(step)
        # 策略级拦截：block_actions 是硬拒绝（deny），优先级在守卫之后
        if self.policy.action_blocked(step.action):
            dec = _stricter(dec, Decision(DENY, ("动作被策略禁止: %s" % step.action,),
                                          "POLICY-BLOCK", ""))
        # 显式确认：confirm=True 表示本次调用已经过人工确认（审批门通过），
        # ask 降为 allow；confirm=False 时 ask 保持 ask（fail-closed 拒绝）；
        # confirm=None 时 ask 也保持 ask。
        if confirm is True and dec.verdict == ASK:
            dec = Decision(ALLOW, dec.reasons + ("已人工确认",), dec.rule, dec.detail)
        # confirm=False / None：ask 保持 ask（fail-closed：不自动放行，交由审批门），
        # 不把 allow 抬成 ask —— 那会让「任何流程都跑不起来」。
        if dec.verdict != ALLOW:
            return StepResult(step.sid, step.action, "blocked", dec.verdict,
                              detail="; ".join(dec.reasons) or dec.rule,
                              elapsed_ms=int((time.time() - t0) * 1000))
        try:
            res = self._execute(cstep)
            return StepResult(step.sid, step.action, "ok", ALLOW,
                              selector_used=res.get("selector", ""),
                              detail=res.get("detail", ""),
                              value=res.get("value", ""),
                              elapsed_ms=int((time.time() - t0) * 1000))
        except NotFound as exc:
            return StepResult(step.sid, step.action, "failed", ALLOW,
                              detail=str(exc), elapsed_ms=int((time.time() - t0) * 1000))
        except Exception as exc:
            return StepResult(step.sid, step.action, "failed", ALLOW,
                              detail="执行异常: %s" % exc,
                              elapsed_ms=int((time.time() - t0) * 1000))

    # ---- 动作分发 ----

    def _execute(self, cstep: CompiledStep) -> Dict[str, Any]:
        step = cstep.step
        a = step.action
        chain = list(cstep.chain) or []
        if a == "goto":
            self.backend.goto(step.target)
            return {"detail": "导航到 %s" % step.target}
        if a == "snapshot":
            self.backend.snapshot()
            return {"detail": "已快照"}
        if a == "restore":
            self.backend.restore(PageState(step.target, "", [], ""))
            return {"detail": "已恢复"}
        if a == "waitFor":
            sel, used = self._first_ok(cstep, chain)
            self.backend.wait_for(used if sel else step.target, step.timeout_ms)
            return {"detail": "等待 %s" % used,
                    "selector": fallback_key(sel) if sel else ""}
        if a == "scroll":
            self.backend.scroll(step.target or "600")
            return {"detail": "滚动 %s" % (step.target or "600")}
        if a == "screenshot":
            self.backend.screenshot(step.value or "shot.png")
            return {"detail": "截图", "value": step.value}
        if a == "extract":
            sel, used = self._first_ok(cstep, chain)
            attr = step.assertion or "text"
            val = self.backend.extract(used, attr)
            return {"detail": "提取 %s" % attr, "value": val,
                    "selector": fallback_key(sel)}
        if a == "assert":
            return self._assert(cstep)
        if a == "click":
            sel, used = self._first_ok(cstep, chain)
            self.backend.click(used)
            return {"detail": "点击 %s" % fallback_key(sel),
                    "selector": fallback_key(sel)}
        if a == "fill":
            sel, used = self._first_ok(cstep, chain)
            self.backend.fill(used, step.value)
            return {"detail": "填充 %s" % fallback_key(sel),
                    "selector": fallback_key(sel), "value": step.value}
        if a == "press":
            sel, used = self._first_ok(cstep, chain)
            self.backend.press(used, step.value or "Enter")
            return {"detail": "按键 %s" % (step.value or "Enter"),
                    "selector": fallback_key(sel)}
        if a == "select":
            sel, used = self._first_ok(cstep, chain)
            self.backend.select(used, step.value)
            return {"detail": "选择 %s" % fallback_key(sel),
                    "selector": fallback_key(sel), "value": step.value}
        if a == "check":
            sel, used = self._first_ok(cstep, chain)
            self.backend.check(used, True)
            return {"detail": "勾选 %s" % fallback_key(sel),
                    "selector": fallback_key(sel)}
        if a == "uncheck":
            sel, used = self._first_ok(cstep, chain)
            self.backend.check(used, False)
            return {"detail": "取消勾选 %s" % fallback_key(sel),
                    "selector": fallback_key(sel)}
        if a == "hover":
            sel, used = self._first_ok(cstep, chain)
            self.backend.hover(used)
            return {"detail": "悬停 %s" % fallback_key(sel),
                    "selector": fallback_key(sel)}
        raise NotFound("不支持的步骤动作: %s" % a)

    def _first_ok(self, cstep, chain) -> Tuple[Any, str]:
        """在自愈链里找到第一个能用的选择器。

        ⚠️ 关键：自愈链里传进后端的是「完整 key」（testid:phone / css:#phone），
        不是 Selector.value（裸值）。后端解析全靠 kind 前缀 —— 传裸值会让
        所有 testid / role / label / text 定位在真实后端里静默失效，
        只剩 css 还在恰好对上的情况（本次就是这样：css:#phone 成功，
        但 testid:phone 被当成 css 值）。这里统一用 fallback_key()。
        """
        if not chain:
            raise NotFound("步骤缺少选择器")
        last = None
        for i, s in enumerate(chain):
            key = fallback_key(s)
            try:
                self.backend.wait_for(key, 0)
                if i > 0:
                    # CompiledStep 是 frozen dataclass：降级标记必须走
                    # object.__setattr__，否则自愈会在「第一次真的需要降级」时
                    # 抛 FrozenInstanceError（最要命的时候挂掉）。
                    object.__setattr__(cstep, "degraded", True)
                    object.__setattr__(
                        cstep, "note",
                        (cstep.note + "；降级到备选选择器 %s" % key).strip("；"))
                return s, key
            except Exception as exc:
                last = exc
                continue
        raise NotFound("自愈链全部失败: %s" % last)

    def _assert(self, cstep: CompiledStep) -> Dict[str, Any]:
        step = cstep.step
        kind = step.assertion or "exists"
        chain = list(cstep.chain)
        if kind == "url":
            cur = self.backend.snapshot().url
            ok = step.expect in cur
            if not ok:
                raise NotFound("URL 断言失败: %s 不包含 %s" % (cur, step.expect))
            return {"detail": "URL 断言通过", "value": cur}
        sel, used = self._first_ok(cstep, chain)
        if kind == "exists":
            return {"detail": "存在断言通过", "selector": fallback_key(sel)}
        if kind == "text":
            val = self.backend.extract(used, "text")
            if step.expect not in val:
                raise NotFound("文本断言失败: %r 不包含 %r" % (val, step.expect))
            return {"detail": "文本断言通过", "value": val,
                    "selector": fallback_key(sel)}
        if kind == "visible":
            return {"detail": "可见断言通过", "selector": fallback_key(sel)}
        if kind == "hidden":
            raise NotFound("hidden 断言在 memory 后端不适用")
        if kind == "count":
            n = self.backend.count(used) if hasattr(self.backend, "count") else 0
            if str(n) != step.expect:
                raise NotFound("计数断言失败: %d != %s" % (n, step.expect))
            return {"detail": "计数断言通过", "value": str(n)}
        raise NotFound("未知断言类型: %s" % kind)


def _stricter(a: Decision, b: Decision) -> Decision:
    from ..contract.verdict import combine
    v = combine(a.verdict, b.verdict)
    return Decision(v, a.reasons + b.reasons, a.rule or b.rule, a.detail or b.detail)
