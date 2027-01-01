"""metrics.report —— 指标汇总与综合质量分。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .etu import effective_token_usage, etu_report
from .pps import prefix_stability, pps_report
from .snr import signal_noise_ratio, snr_report

# 综合质量分的默认权重（三分项合计 1.0）
DEFAULT_WEIGHTS = {"snr": 0.45, "etu": 0.35, "pps": 0.20}


@dataclass
class QualityScore:
    snr: float = 0.0
    etu: float = 0.0
    pps: float = 0.0
    total: float = 0.0
    grade: str = "C"

    def as_dict(self) -> Dict[str, Any]:
        return {"snr": self.snr, "etu": self.etu, "pps": self.pps,
                "total": self.total, "grade": self.grade}


def grade_of(score: float) -> str:
    if score >= 0.85:
        return "A"
    if score >= 0.70:
        return "B"
    if score >= 0.50:
        return "C"
    return "D"


def quality_score(snr: float, etu: float, pps: float,
                  weights: Optional[Dict[str, float]] = None) -> QualityScore:
    """综合分 = 信噪比×0.45 + 有效占比×0.35 + 前缀稳定×0.20（可改权重）。"""
    w = dict(DEFAULT_WEIGHTS)
    if weights:
        w.update(weights)
    total = (max(0.0, min(1.0, snr)) * w.get("snr", 0.45)
             + max(0.0, min(1.0, etu)) * w.get("etu", 0.35)
             + max(0.0, min(1.0, pps)) * w.get("pps", 0.20))
    total = round(total, 6)
    return QualityScore(snr=round(snr, 6), etu=round(etu, 6),
                        pps=round(pps, 6), total=total, grade=grade_of(total))


@dataclass
class MetricsReport:
    snr: Dict[str, Any] = field(default_factory=dict)
    etu: Dict[str, Any] = field(default_factory=dict)
    pps: Dict[str, Any] = field(default_factory=dict)
    quality: QualityScore = field(default_factory=QualityScore)
    labels: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {"snr": self.snr, "etu": self.etu, "pps": self.pps,
                "quality": self.quality.as_dict(), "labels": list(self.labels)}


def evaluate(items, *, prefix_a=None, prefix_b=None,
             snr_threshold: float = 0.6, etu_threshold: float = 0.5,
             pps_threshold: float = 0.8,
             weights: Optional[Dict[str, float]] = None) -> MetricsReport:
    """一次算完三种指标 + 综合分 + 异常标签。"""
    sr = snr_report(items, threshold=snr_threshold)
    er = etu_report(items, threshold=etu_threshold)
    pr = pps_report(prefix_a, prefix_b, threshold=pps_threshold)
    q = quality_score(sr["snr"], er["etu"], pr["pps"], weights=weights)
    labels = []
    if not sr["ok"]:
        labels.append("low_snr")
    if not er["ok"]:
        labels.append("low_etu")
    if not pr["ok"]:
        labels.append("unstable_prefix")
    if q.grade in ("C", "D"):
        labels.append("degraded")
    return MetricsReport(snr=sr, etu=er, pps=pr, quality=q, labels=labels)
