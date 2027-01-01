"""技能注册表：加载、索引、缓存。"""

from __future__ import annotations

from typing import Dict, List, Optional

from ..compile.gate import Plan
from ..compile.loader import load_dir
from ..contract.errors import NotFound


class Registry:
    def __init__(self, root: Optional[str] = None) -> None:
        self.root = root
        self._plans: Dict[str, Plan] = {}

    def load_dir(self, root: Optional[str] = None) -> int:
        r = root or self.root
        if not r:
            raise NotFound("注册表没有指定技能目录")
        for _name, plan in load_dir(r):
            self._plans[plan.skill.name] = plan
        return len(self._plans)

    def add(self, plan: Plan) -> None:
        self._plans[plan.skill.name] = plan

    def get(self, name: str) -> Plan:
        if name not in self._plans:
            raise NotFound("技能不存在: %s" % name)
        return self._plans[name]

    def names(self) -> List[str]:
        return sorted(self._plans)

    def all(self) -> List[Plan]:
        return [self._plans[k] for k in self.names()]

    def __len__(self) -> int:
        return len(self._plans)

    def __contains__(self, name: str) -> bool:
        return name in self._plans
