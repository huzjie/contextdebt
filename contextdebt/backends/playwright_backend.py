"""Playwright 后端适配器（可选依赖）。

`playwright` 不是必装依赖：本项目所有核心逻辑都不需要它。
装了就真跑，没装就给出清晰错误，不静默降级到 memory 后端 ——
「看起来在跑真实浏览器，其实跑的是内存模拟」是最危险的失败模式。

用法：
    pip install playwright && playwright install chromium
    python -m contextdebt run skill.md --backend playwright
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ..contract.errors import BackendError, NotFound
from ..lex import selector as sel_mod
from .base import Backend, PageState


class PlaywrightBackend(Backend):
    name = "playwright"

    def __init__(self, headless: bool = True, timeout_ms: int = 15000) -> None:
        self.headless = headless
        self.timeout_ms = timeout_ms
        self._pw = None
        self._browser = None
        self._page = None
        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except ImportError as exc:  # pragma: no cover - 可选依赖
            raise BackendError(
                "未安装 playwright。请执行: pip install playwright && "
                "playwright install chromium", detail=str(exc))
        self._sync = sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=headless)
        self._page = self._browser.new_page()

    # ---- 选择器归一化 ----

    def _locator(self, selector: str):
        try:
            s = sel_mod.parse_one(selector)
        except Exception:
            return self._page.locator(selector)
        if s.kind == "css":
            return self._page.locator(s.value)
        if s.kind == "testid":
            return self._page.locator("[data-testid='%s']" % s.value)
        if s.kind == "role":
            name = s.name.split("=")[-1] if s.name else None
            try:
                if name:
                    return self._page.get_by_role(s.value, name=name)
                return self._page.get_by_role(s.value)
            except Exception:
                return self._page.locator(s.value)
        if s.kind == "label":
            return self._page.get_by_label(s.value)
        if s.kind == "text":
            return self._page.get_by_text(s.value)
        return self._page.locator(s.value)

    # ---- 协议 ----

    def goto(self, url: str) -> PageState:
        self._page.goto(url, timeout=self.timeout_ms)
        return self.snapshot()

    def click(self, selector: str) -> Dict[str, Any]:
        self._locator(selector).first.click(timeout=self.timeout_ms)
        return {"ok": True, "node": selector}

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        self._locator(selector).first.fill(value, timeout=self.timeout_ms)
        return {"ok": True, "node": selector}

    def press(self, selector: str, key: str) -> Dict[str, Any]:
        self._locator(selector).first.press(key, timeout=self.timeout_ms)
        return {"ok": True, "node": selector, "key": key}

    def select(self, selector: str, value: str) -> Dict[str, Any]:
        self._locator(selector).first.select_option(value, timeout=self.timeout_ms)
        return {"ok": True, "node": selector, "value": value}

    def check(self, selector: str, checked: bool) -> Dict[str, Any]:
        loc = self._locator(selector).first
        (loc.check() if checked else loc.uncheck())
        return {"ok": True, "node": selector, "checked": checked}

    def hover(self, selector: str) -> Dict[str, Any]:
        self._locator(selector).first.hover(timeout=self.timeout_ms)
        return {"ok": True, "node": selector}

    def scroll(self, target: str) -> Dict[str, Any]:
        self._page.evaluate("window.scrollBy(0, %s)" % (int(target) if target.isdigit() else 600))
        return {"ok": True}

    def wait_for(self, selector: str, timeout_ms: int = 0) -> Dict[str, Any]:
        self._locator(selector).first.wait_for(timeout=timeout_ms or self.timeout_ms)
        return {"ok": True, "node": selector}

    def extract(self, selector: str, attr: str = "text") -> str:
        loc = self._locator(selector).first
        if attr == "text":
            return loc.inner_text(timeout=self.timeout_ms)
        if attr == "value":
            return loc.input_value(timeout=self.timeout_ms)
        return loc.get_attribute(attr) or ""

    def snapshot(self) -> PageState:
        return PageState(self._page.url, self._page.title(), [], "")

    def restore(self, state: PageState) -> None:
        self._page.goto(state.url, timeout=self.timeout_ms)

    def screenshot(self, path: str) -> str:
        self._page.screenshot(path=path)
        return path

    def close(self) -> None:
        if self._browser is not None:
            self._browser.close()
        if self._pw is not None:
            self._pw.stop()
