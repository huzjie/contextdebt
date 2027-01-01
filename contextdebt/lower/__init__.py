"""lower —— 协议编解码（内存后端 / HTTP 网关的「线格式」）。

这一层不依赖具体后端：它只负责把 HTTP 网关的请求/响应与内部
对象互转。shared 模块是「契约就是数据」的落地点。
"""

from .shared import WireError, decode_request, encode_response
from .http import HttpClient, HttpResponse, post_check, get_stats
from .ws import Frame, decode_frame, encode_frame

__all__ = [
    "WireError", "decode_request", "encode_response",
    "HttpClient", "HttpResponse", "post_check", "get_stats",
    "Frame", "decode_frame", "encode_frame",
]
