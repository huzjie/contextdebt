"""ops.probe —— 健康探针（本地 / HTTP）。"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ProbeResult:
    name: str
    ok: bool
    latency_ms: int = 0
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "ok": self.ok,
                "latency_ms": self.latency_ms, "detail": self.detail}


def http_probe(url: str, timeout: float = 3.0, expect: int = 200) -> ProbeResult:
    import time
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            ok = resp.status == expect
            body = resp.read()[:200]
            ms = int((time.time() - t0) * 1000)
            return ProbeResult("http:" + url, ok, ms,
                               body.decode("utf-8", "replace")[:80])
    except Exception as exc:
        return ProbeResult("http:" + url, False,
                           int((time.time() - t0) * 1000), str(exc)[:80])


def probe_all(probes: List[Dict[str, Any]]) -> List[ProbeResult]:
    out: List[ProbeResult] = []
    for p in probes or []:
        kind = p.get("kind", "http")
        if kind == "http":
            out.append(http_probe(p["url"], p.get("timeout", 3.0),
                                  p.get("expect", 200)))
        elif kind == "file":
            import os
            ok = os.path.isfile(p.get("path", ""))
            out.append(ProbeResult("file:" + str(p.get("path", "")), ok, 0,
                                   "exists" if ok else "missing"))
        else:
            out.append(ProbeResult(str(kind), False, 0, "unknown probe kind"))
    return out
