"""metrics.collectors —— 指标采集器（可流式消费观测事件）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..ranklib import mean


@dataclass
class MetricsSink:
    name: str = "sink"
    ok: bool = True
    detail: str = ""


class MetricsCollector:
    """把一系列观测事件聚合成指标样本。

    事件格式（dict）：
      {"name": "snr"|"etu"|"pps", "value": 0.7, "labels": [...]}
    或直接 claim / 一行一个（自动补 name）。
    """

    def __init__(self) -> None:
        self._samples: List[Dict[str, Any]] = []

    def record(self, name: str, value: float, labels: Optional[List[str]] = None) -> Dict[str, Any]:
        s = {"name": name, "value": float(value), "labels": list(labels or [])}
        self._samples.append(s)
        return s

    def feed(self, events: List[Dict[str, Any]]) -> int:
        n = 0
        for e in events or []:
            if "name" in e and "value" in e:
                self.record(str(e["name"]), float(e["value"]), e.get("labels"))
                n += 1
        return n

    def __len__(self) -> int:
        return len(self._samples)

    def names(self) -> List[str]:
        seen: List[str] = []
        for s in self._samples:
            if s["name"] not in seen:
                seen.append(s["name"])
        return seen

    def summary(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for nm in self.names():
            vs = [s["value"] for s in self._samples if s["name"] == nm]
            out[nm] = {
                "count": len(vs),
                "mean": round(mean(vs), 6),
                "min": round(min(vs), 6),
                "max": round(max(vs), 6),
                "last": round(vs[-1], 6),
            }
        return out

    def counters(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for s in self._samples:
            for lb in s.get("labels") or []:
                counts[lb] = counts.get(lb, 0) + 1
        return counts

    def reset(self) -> None:
        self._samples.clear()
