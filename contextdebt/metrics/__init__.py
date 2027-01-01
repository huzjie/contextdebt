"""metrics —— 上下文健康度指标（三个可测量的缓存指标 + 报告）。

  snr        上下文信噪比：有效 token / 总 token（高信号占比）
  etu        有效 token 占比：被真正用到的条目的 token / 总 token
  pps        静态前缀稳定性：两版上下文的最长公共前缀比（KV cache 命中）
"""

from .collectors import MetricsCollector, MetricsSink
from .snr import signal_noise_ratio, snr_report
from .etu import effective_token_usage, etu_report
from .pps import prefix_stability, pps_report
from .report import MetricsReport, QualityScore, evaluate, quality_score

__all__ = [
    "MetricsCollector", "MetricsSink",
    "signal_noise_ratio", "snr_report",
    "effective_token_usage", "etu_report",
    "prefix_stability", "pps_report",
    "MetricsReport", "QualityScore", "quality_score", "evaluate",
]
