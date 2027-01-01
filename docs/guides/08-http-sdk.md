# HTTP 服务与 SDK

## HTTP

```bash
python -m contextdebt serve --port 8080   # 也可用 httpapi.serve
```

| 路径 | 方法 | 说明 |
| --- | --- | --- |
| /healthz | GET | 存活 |
| /stats | GET | 请求计数 |
| /v1/compile | POST | 编译技能文本 |
| /v1/check | POST | 守卫扫描文本 |

只读接口，无写接口。413 之前先把 body 读完（Windows WinError 10053）。

## SDK

```python
from contextdebt.sdk import Client
c = Client()                      # 默认 memory 后端
out = c.run(skill_text, confirm=True)
print(out.report.ok, out.ledger.verify())
```
