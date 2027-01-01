# 0010 策略必须接进引擎

## 决策

`_step` 里判 `policy.action_blocked(step.action)`，命中 → DENY（rule=POLICY-BLOCK）。

## 理由

策略只在配置里躺着 = `写了但没生效`，是最隐蔽的一类 bug。
