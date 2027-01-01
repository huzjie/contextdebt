# 策略配置

## 字段

| 字段 | 说明 |
| --- | --- |
| allow_hosts | 白名单（支持 `*.example.com`） |
| deny_hosts | 黑名单（优先于白名单） |
| block_actions | 硬拒绝的动作（→ deny） |
| confirm_actions | 需要确认的动作 |
| confirm | 是否开启语义确认 |
| max_steps / max_tokens | 预算 |
| allow_schemes | URL scheme 白名单 |

未知键一律 `ConfigError` —— 避免 `写了但没生效`。

## 预设

`configs/presets/` 下有 10 份预设：allow-all / standard / strict /
read-only / no-confirm / bank-deny / permissive / tight-budget /
https-only / audit。
