"""HTTP 后端：把协议转发给远端浏览器网格（hub）。

只做协议映射，不做业务逻辑 —— 业务逻辑在 replay 层。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from ..contract.errors import BackendError
from .base import Backend, PageState


class HttpBackend(Backend):
    name = "http"

    def __init__(self, base_url: str, token: str = "", timeout: int = 20) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _post(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + path, data=data,
            headers={"Content-Type": "application/json",
                     **({"Authorization": "Bearer %s" % self.token} if self.token else {})},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as exc:
            raise BackendError("HTTP 后端不可达: %s" % exc)
        try:
            return json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            raise BackendError("HTTP 后端返回的不是 JSON")

    def goto(self, url: str) -> PageState:
        d = self._post("/v1/goto", {"url": url})
        return PageState(url=d.get("url", url), title=d.get("title", ""),
                         nodes=d.get("nodes", []), text=d.get("text", ""))

    def click(self, selector: str) -> Dict[str, Any]:
        return self._post("/v1/click", {"selector": selector})

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        return self._post("/v1/fill", {"selector": selector, "value": value})

    def press(self, selector: str, key: str) -> Dict[str, Any]:
        return self._post("/v1/press", {"selector": selector, "key": key})

    def select(self, selector: str, value: str) -> Dict[str, Any]:
        return self._post("/v1/select", {"selector": selector, "value": value})

    def check(self, selector: str, checked: bool) -> Dict[str, Any]:
        return self._post("/v1/check", {"selector": selector, "checked": checked})

    def hover(self, selector: str) -> Dict[str, Any]:
        return self._post("/v1/hover", {"selector": selector})

    def scroll(self, target: str) -> Dict[str, Any]:
        return self._post("/v1/scroll", {"target": target})

    def wait_for(self, selector: str, timeout_ms: int = 0) -> Dict[str, Any]:
        return self._post("/v1/wait", {"selector": selector, "timeout_ms": timeout_ms})

    def extract(self, selector: str, attr: str = "text") -> str:
        d = self._post("/v1/extract", {"selector": selector, "attr": attr})
        return str(d.get("value", ""))

    def snapshot(self) -> PageState:
        d = self._post("/v1/snapshot", {})
        return PageState(d.get("url", ""), d.get("title", ""),
                         d.get("nodes", []), d.get("text", ""))

    def restore(self, state: PageState) -> None:
        self._post("/v1/restore", state.as_dict())

    def screenshot(self, path: str) -> str:
        self._post("/v1/screenshot", {"path": path})
        return path
