"""lower.http —— 极简 HTTP 客户端（stdlib urllib，带超时与重试）。"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class HttpResponse:
    status: int = 0
    body: bytes = b""
    headers: Dict[str, str] = field(default_factory=dict)

    def json(self) -> Optional[Any]:
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None


class HttpClient:
    def __init__(self, base: str = "http://127.0.0.1:8080", timeout: float = 10.0,
                 retries: int = 1) -> None:
        self.base = base.rstrip("/")
        self.timeout = timeout
        self.retries = retries

    def request(self, method: str, path: str, body: Optional[bytes] = None,
                headers: Optional[Dict[str, str]] = None) -> HttpResponse:
        url = self.base + path
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        last_err = ""
        for _ in range(self.retries + 1):
            try:
                req = urllib.request.Request(url, data=body, headers=h, method=method)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return HttpResponse(status=resp.status, body=resp.read(),
                                        headers=dict(resp.headers))
            except urllib.error.HTTPError as exc:
                return HttpResponse(status=exc.code, body=exc.read(),
                                    headers=dict(exc.headers or {}))
            except Exception as exc:  # 网络层错误
                last_err = str(exc)
        return HttpResponse(status=0, body=last_err.encode("utf-8"))

    def get(self, path: str) -> HttpResponse:
        return self.request("GET", path)

    def post(self, path: str, payload: Dict[str, Any]) -> HttpResponse:
        return self.request("POST", path, body=json.dumps(payload).encode("utf-8"))


def post_check(client: HttpClient, payload: Dict[str, Any]) -> HttpResp:
    return client.post("/v1/check", payload)


def get_stats(client: HttpClient) -> HttpResponse:
    return client.get("/v1/stats")
