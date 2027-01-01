# 0019 413 之前先把 body 读完

## 决策

`_read_body` 超过上限时先把剩余 body 读完再回 413。

## 理由

Windows 上提前关连接会 WinError 10053，客户端拿不到响应。
