# 配方：调一份策略预设

## 1. 复制一份预设

```bash
cp configs/presets/standard.json configs/presets/my-team.json
```

## 2. 改字段

```json
{
  "allow_hosts": ["*.shop.example.com"],
  "deny_hosts": ["*.bank.example.com"],
  "block_actions": ["eval", "download"],
  "confirm_actions": ["click"],
  "confirm": true,
  "max_steps": 120,
  "max_tokens": 12000,
  "allow_schemes": ["https"]
}
```

## 3. 校验

```bash
python tools/check_presets.py
```

## 关键

未知键会被 `ConfigError` 拒绝 —— 宁可报错，也别让配置「写了没生效」。
