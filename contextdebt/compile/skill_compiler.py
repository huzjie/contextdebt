"""技能编译器：把 SKILL.md 文本编译成 Skill 对象。

pipeline:
    frontmatter + 正文
      → 元信息（name / version / skills / tags）
      → 步骤数组（每步解析 + 校验动作白名单 + 解析选择器）
      → 拒绝重复步骤 id / 未知动作 / 空选择器
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ..contract.errors import SpecError
from ..contract.models import ACTIONS, Skill, Step
from ..lex import frontmatter, selector as sel_mod


def step_from_dict(index: int, data: Dict[str, Any]) -> Step:
    if not isinstance(data, dict):
        raise SpecError("步骤 %d 不是对象" % index)
    action = str(data.get("action") or "").strip()
    if action not in ACTIONS:
        raise SpecError("步骤 %d 的 action 不在白名单: %r" % (index, action))
    raw_sel = data.get("selectors") or []
    if isinstance(raw_sel, str):
        raw_sel = [s.strip() for s in raw_sel.split(";") if s.strip()]
    selectors = []
    for s in raw_sel:
        if isinstance(s, str):
            selectors.append(sel_mod.parse_one(s))
        elif isinstance(s, dict):
            kind = str(s.get("kind", "")).strip()
            value = str(s.get("value", "")).strip()
            pri = int(s.get("priority", 0))
            if kind and value:
                from ..contract.models import Selector
                selectors.append(Selector(kind, value, pri, str(s.get("name", ""))))
            else:
                raise SpecError("步骤 %d 的选择器缺 kind/value" % index)
        else:
            raise SpecError("步骤 %d 的选择器类型不支持: %r" % (index, s))
    return Step(
        index=index,
        action=action,
        target=str(data.get("target") or ""),
        value=str(data.get("value") or ""),
        assertion=str(data.get("assertion") or ""),
        expect=str(data.get("expect") or ""),
        selectors=tuple(selectors),
        description=str(data.get("description") or ""),
        timeout_ms=int(data.get("timeout_ms") or 0),
        destructive=bool(data.get("destructive") or False),
    )


def compile_text(text: str, *, origin: str = "") -> Skill:
    meta, body, raw_steps = frontmatter.load(text)
    name = str(meta.get("name") or "").strip()
    if not name:
        raise SpecError("技能缺少 name")
    version = str(meta.get("version") or "1.0.0")
    skills = meta.get("skills") or []
    tags = meta.get("tags") or []
    if isinstance(skills, str):
        skills = [x.strip() for x in skills.split(",") if x.strip()]
    if isinstance(tags, str):
        tags = [x.strip() for x in tags.split(",") if x.strip()]
    steps: List[Step] = []
    seen_ids = set()
    for i, rs in enumerate(raw_steps):
        st = step_from_dict(i, rs)
        if st.sid in seen_ids:
            raise SpecError("重复步骤 id: %s" % st.sid)
        seen_ids.add(st.sid)
        steps.append(st)
    if not steps:
        raise SpecError("技能 %s 没有任何步骤" % name)
    return Skill(
        name=name,
        version=version,
        summary=str(meta.get("summary") or ""),
        skills=tuple(skills),
        steps=tuple(steps),
        tags=tuple(tags),
        origin=origin,
    )
