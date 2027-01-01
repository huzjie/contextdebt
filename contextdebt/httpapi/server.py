"""最小 HTTP 服务（只读）：GET /healthz /stats，POST /v1/compile /v1/check。

只读接口，无写接口 —— 安全边界。413 之前先把 body 读完，
否则 Windows 上提前关连接会 WinError 10053，客户端拿不到响应。
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

MAX_BODY = 1 << 20  # 1 MiB


def _read_body(handler) -> bytes:
    try:
        n = int(handler.headers.get("Content-Length") or 0)
    except ValueError:
        n = 0
    if n <= 0:
        return b""
    if n > MAX_BODY:
        # 先把剩余 body 读完再回 413
        remaining = n
        while remaining > 0:
            chunk = handler.rfile.read(min(65536, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
        return b""
    return handler.rfile.read(n)


class Handler(BaseHTTPRequestHandler):
    server_version = "contextdebt/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        return

    def _send(self, code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except BrokenPipeError:
            pass

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        app = self.server.app  # type: ignore[attr-defined]
        if path == "/healthz":
            self._send(200, {"ok": True, "service": "contextdebt"})
            return
        if path == "/stats":
            self._send(200, app.stats())
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        body = _read_body(self)
        app = self.server.app  # type: ignore[attr-defined]
        if not body:
            if path in ("/v1/compile", "/v1/check", "/v1/debt", "/v1/metrics",
                        "/v1/audit"):
                self._send(413, {"error": "请求体为空或过大"})
                return
            self._send(400, {"error": "缺少请求体"})
            return
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {"error": "不是合法 JSON"})
            return
        if path == "/v1/compile":
            text = str(data.get("skill") or "")
            if not text:
                self._send(400, {"error": "缺少 skill 文本"})
                return
            try:
                from ..compile.gate import compile_skill
                plan = compile_skill(text)
                self._send(200, {"ok": True, "digest": plan.digest,
                                 "steps": plan.skill.step_count,
                                 "warnings": plan.warnings})
            except Exception as exc:
                self._send(200, {"ok": False, "error": str(exc)})
            return
        if path == "/v1/check":
            from ..guard.engine import check_text
            dec = check_text(str(data.get("text") or ""))
            self._send(200, {"ok": True, "verdict": dec.verdict,
                             "reasons": list(dec.reasons), "rule": dec.rule})
            return
        if path == "/v1/debt":
            from ..debt.model import DebtItem, DebtScope
            from ..debt.engine import decide_compaction
            items = []
            for i, d in enumerate(data.get("items") or []):
                try:
                    items.append(DebtItem(
                        kind=str(d.get("kind", "note")),
                        text=str(d.get("text", "")),
                        tokens=int(d.get("tokens", 0)),
                        id=str(d.get("id", "")),
                        created_at=float(d.get("created_at", 0.0)),
                        atime=float(d.get("atime", 0.0)),
                        access_count=int(d.get("access_count", 0)),
                        pin=bool(d.get("pin", False)),
                        poison=bool(d.get("poison", False)),
                        expires=float(d.get("expires", 0.0)),
                        seq=int(d.get("seq", i)),
                    ))
                except (ValueError, TypeError) as exc:
                    self._send(400, {"error": "第 %d 条不合法: %s" % (i, exc)})
                    return
            scope = DebtScope(budget=int(data.get("budget", 0)))
            now = float(data.get("now", 0.0))
            plan = decide_compaction(items, now, scope)
            self._send(200, {"ok": True, "verdict": plan.verdict,
                             "reasons": list(plan.reasons),
                             "evict": [i.id for i in plan.evict],
                             "keep": [i.id for i in plan.keep],
                             "tokens_before": plan.tokens_before,
                             "tokens_after": plan.tokens_after})
            return
        if path == "/v1/metrics":
            from ..metrics.report import evaluate
            items = data.get("items") or []
            rep = evaluate(items, prefix_a=data.get("prefix_a"),
                           prefix_b=data.get("prefix_b"))
            self._send(200, {"ok": True, "report": rep.as_dict()})
            return
        if path == "/v1/audit":
            from ..reason.model import TraceStep
            from ..reason.grader import grade_trace
            steps = [TraceStep.from_dict(d) for d in (data.get("steps") or [])]
            rep = grade_trace(steps)
            self._send(200, {"ok": True, "report": rep.as_dict()})
            return
        self._send(404, {"error": "not found"})


class App:
    def __init__(self) -> None:
        self.requests = 0
        self.errors = 0

    def stats(self) -> Dict[str, Any]:
        return {"requests": self.requests, "errors": self.errors}


def build(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer((host, port), Handler)
    srv.app = App()  # type: ignore[attr-defined]
    return srv


def serve(host: str = "127.0.0.1", port: int = 8080) -> None:  # pragma: no cover
    srv = build(host, port)
    print("contextdebt api on http://%s:%d" % (host, port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
