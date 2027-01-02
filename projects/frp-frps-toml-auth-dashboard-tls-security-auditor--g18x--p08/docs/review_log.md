# Review & Remediation Log — P08 (frp-frps-toml-auth-dashboard-tls-security-auditor--g18x--p08)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 1 independent adversarial reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 兼容 FRP 新版 TOML 嵌套字段与默认值推断（默认 tls.force=false 显式预警）。
- 加入 webServer 绑定地址 IPv6 通配检测与强认证加固校验。

## Post-Remediation Verification

V2 红队整改后单元测试全通，精准检出弱 auth.token、tls.force=false、暴露的 webServer Dashboard、缺失 allowPorts 与 sshTunnelGateway 开启风险。
