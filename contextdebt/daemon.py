"""守护进程入口：起 HTTP 服务（systemd / Docker 都走这里）。"""

from __future__ import annotations

import sys


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    port = 8080
    host = "0.0.0.0"
    for i, a in enumerate(argv):
        if a == "--port" and i + 1 < len(argv):
            port = int(argv[i + 1])
        if a == "--host" and i + 1 < len(argv):
            host = argv[i + 1]
    from .httpapi import serve
    serve(host, port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
