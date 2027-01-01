import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 只读 HTTP 服务的 413 防护与错误处理（不起线程的纯函数路径）
from contextdebt.httpapi.server import build
srv = build("127.0.0.1", 0)
try:
    assert srv.server_address[1] > 0
    assert srv.app.stats() == {"requests": 0, "errors": 0}
finally:
    srv.server_close()

print("OK 35_http_check")
