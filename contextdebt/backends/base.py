"""后端协议：真实的浏览器自动化后端要实现这些方法。

实现只要能提供：
  goto / click / fill / press / select / check / extract / snapshot ...
但为了让「编译 → 重放」可以完全脱离真实浏览器验证，项目自带
DeterministicBackend（内存 DOM 模拟器），它实现了同一个协议。

真实后端（Playwright / CDP）通过 `backends/playwright_backend.py` 的
适配器接入 —— 见该文件的说明。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PageState:
    """页面快照：DOM 节点列表 + URL + 标题。"""

    url: str = "about:blank"
    title: str = ""
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    text: str = ""

    def copy(self) -> "PageState":
        return PageState(
            url=self.url,
            title=self.title,
            nodes=[dict(n) for n in self.nodes],
            text=self.text,
        )

    def as_dict(self) -> dict:
        return {"url": self.url, "title": self.title,
                "nodes": [dict(n) for n in self.nodes], "text": self.text}


class Backend:
    """后端协议（鸭子类型即可）。"""

    name = "base"

    def goto(self, url: str) -> PageState:
        raise NotImplementedError

    def click(self, selector: str) -> Dict[str, Any]:
        raise NotImplementedError

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        raise NotImplementedError

    def press(self, selector: str, key: str) -> Dict[str, Any]:
        raise NotImplementedError

    def select(self, selector: str, value: str) -> Dict[str, Any]:
        raise NotImplementedError

    def check(self, selector: str, checked: bool) -> Dict[str, Any]:
        raise NotImplementedError

    def hover(self, selector: str) -> Dict[str, Any]:
        raise NotImplementedError

    def scroll(self, target: str) -> Dict[str, Any]:
        raise NotImplementedError

    def wait_for(self, selector: str, timeout_ms: int = 0) -> Dict[str, Any]:
        raise NotImplementedError

    def extract(self, selector: str, attr: str = "text") -> str:
        raise NotImplementedError

    def snapshot(self) -> PageState:
        raise NotImplementedError

    def restore(self, state: PageState) -> None:
        raise NotImplementedError

    def screenshot(self, path: str) -> str:
        raise NotImplementedError
