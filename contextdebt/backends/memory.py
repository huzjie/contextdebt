"""确定性内存 DOM 后端。

它不是「假实现」——它是「不依赖浏览器的可复算后端」：
同一份站点描述 + 同一份技能，永远产出同一份结果与账本。
项目里所有单元测试与示例都用它，真实后端只是把同一份协议换成
Playwright 的 Page。

站点描述（Site）是 JSON：
    {
      "pages": {
        "https://shop.example.com/cart": {
          "title": "...",
          "text": "...",
          "nodes": [
            {"sel": ["testid:checkout", "css:#checkout", "role:button[Name=结算]"],
             "tag": "button", "text": "结算", "attrs": {"data-testid": "checkout"}},
            ...
          ]
        }
      }
    }
"""

from __future__ import annotations

import copy
import json
import os
from typing import Any, Dict, List, Optional

from ..contract.errors import BackendError, NotFound
from ..lex import selector as sel_mod
from .base import Backend, PageState


def _node_id(n: Dict[str, Any]) -> str:
    return str(n.get("id") or n.get("text") or n.get("tag") or "node")


class MemoryBackend(Backend):
    name = "memory"

    def __init__(self, site: Optional[Dict[str, Any]] = None) -> None:
        self.site: Dict[str, Any] = copy.deepcopy(site or {"pages": {}})
        self.url = "about:blank"
        self.title = ""
        self.nodes: List[Dict[str, Any]] = []
        self.text = ""
        self.filled: Dict[str, str] = {}
        self.checked: Dict[str, bool] = {}
        self.clicks: List[str] = []
        self.history: List[str] = []

    # ---- 加载 ----

    @classmethod
    def from_file(cls, path: str) -> "MemoryBackend":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls(data)

    # ---- 选择器匹配 ----

    def _match_node(self, selector: str) -> Optional[Dict[str, Any]]:
        try:
            s = sel_mod.parse_one(selector)
        except Exception:
            return None
        for n in self.nodes:
            sels = n.get("sel") or []
            if isinstance(sels, str):
                sels = [sels]
            for raw in sels:
                if raw == selector:
                    return n
                if s.kind == "testid":
                    if raw == "testid:%s" % s.value or n.get("attrs", {}).get("data-testid") == s.value:
                        return n
                if s.kind == "css" and raw == "css:%s" % s.value:
                    return n
                if s.kind == "role":
                    key = "role:%s" % s.value
                    if raw == key or raw.startswith(key + "["):
                        return n
                    if str(n.get("role", "")).lower() == s.value.lower():
                        return n
                if s.kind == "text" and (s.value in str(n.get("text", "")) or raw == "text:%s" % s.value):
                    return n
                if s.kind == "label" and (raw == "label:%s" % s.value or
                                          str(n.get("attrs", {}).get("label", "")) == s.value):
                    return n
        return None

    def _require(self, selector: str) -> Dict[str, Any]:
        n = self._match_node(selector)
        if n is None:
            raise NotFound("选择器未匹配: %s" % selector)
        return n

    # ---- 导航 ----

    def goto(self, url: str) -> PageState:
        pages = self.site.get("pages", {})
        page = pages.get(url)
        if page is None:
            # 允许前缀匹配（带 query 的 URL）
            for key, val in pages.items():
                if url.startswith(key):
                    page = val
                    break
        if page is None:
            raise NotFound("站点里没有这个页面: %s" % url)
        self.url = url
        self.title = str(page.get("title", ""))
        self.nodes = [dict(n) for n in page.get("nodes", [])]
        self.text = str(page.get("text", "")) or " ".join(
            str(n.get("text", "")) for n in self.nodes)
        self.history.append("goto:%s" % url)
        return self.snapshot()

    # ---- 交互 ----

    def click(self, selector: str) -> Dict[str, Any]:
        n = self._require(selector)
        self.clicks.append(selector)
        self.history.append("click:%s" % selector)
        # 若节点声明了跳转，就跳转
        to = n.get("to")
        if to:
            try:
                self.goto(to)
            except NotFound:
                pass
        return {"ok": True, "node": _node_id(n)}

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        n = self._require(selector)
        n["value"] = value
        self.filled[selector] = value
        self.history.append("fill:%s" % selector)
        return {"ok": True, "node": _node_id(n)}

    def press(self, selector: str, key: str) -> Dict[str, Any]:
        n = self._require(selector)
        self.history.append("press:%s:%s" % (selector, key))
        return {"ok": True, "node": _node_id(n), "key": key}

    def select(self, selector: str, value: str) -> Dict[str, Any]:
        n = self._require(selector)
        n["value"] = value
        self.history.append("select:%s" % selector)
        return {"ok": True, "node": _node_id(n), "value": value}

    def check(self, selector: str, checked: bool) -> Dict[str, Any]:
        n = self._require(selector)
        n["checked"] = checked
        self.checked[selector] = checked
        self.history.append("check:%s:%s" % (selector, checked))
        return {"ok": True, "node": _node_id(n), "checked": checked}

    def hover(self, selector: str) -> Dict[str, Any]:
        n = self._require(selector)
        self.history.append("hover:%s" % selector)
        return {"ok": True, "node": _node_id(n)}

    def scroll(self, target: str) -> Dict[str, Any]:
        self.history.append("scroll:%s" % target)
        return {"ok": True}

    def wait_for(self, selector: str, timeout_ms: int = 0) -> Dict[str, Any]:
        n = self._require(selector)
        self.history.append("waitFor:%s" % selector)
        return {"ok": True, "node": _node_id(n)}

    # ---- 提取 ----

    def extract(self, selector: str, attr: str = "text") -> str:
        n = self._require(selector)
        if attr == "text":
            return str(n.get("text", ""))
        if attr == "value":
            return str(n.get("value", ""))
        if attr == "href":
            return str(n.get("attrs", {}).get("href", n.get("href", "")))
        return str(n.get("attrs", {}).get(attr, n.get(attr, "")))

    # ---- 快照 ----

    def snapshot(self) -> PageState:
        return PageState(self.url, self.title,
                         [dict(n) for n in self.nodes], self.text)

    def restore(self, state: PageState) -> None:
        self.url = state.url
        self.title = state.title
        self.nodes = [dict(n) for n in state.nodes]
        self.text = state.text
        self.history.append("restore:%s" % state.url)

    def screenshot(self, path: str) -> str:
        return path

    # ---- 便利 ----

    def exists(self, selector: str) -> bool:
        return self._match_node(selector) is not None

    def count(self, selector: str) -> int:
        n = 0
        for node in self.nodes:
            sels = node.get("sel") or []
            if isinstance(sels, str):
                sels = [sels]
            if selector in sels:
                n += 1
        return n
