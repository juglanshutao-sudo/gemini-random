# Review & Remediation Log — P08 (chrony-conf-ntp-nts-amplification-security-auditor--g16v--p08)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 改用 ipaddress.ip_network 检测前缀长度 <=4 或非私有公网 allow，封堵 0.0.0.0/1 + 128.0.0.0/1 拆分绕过；仅放行回环与 Unix Socket 的 bindcmdaddress。
- 用 net.is_loopback 消除 cmdallow 127.0.0.1/32 与 ::1/128 的 CRITICAL 误报，并感知 cmdport 0 禁用控制端口场景。
- 改为逐条检查 server/pool/peer 的 nts 标记并新增 nocerttimecheck 1 检测；% 仅在行首视为注释以保护 IPv6 Zone ID。

## Post-Remediation Verification

全部红队绕过与回环误报回归测试通过（2/2 OK），精准拦截 0.0.0.0/1、bindcmdaddress 10.0.0.5、混合明文 pool 与 nocerttimecheck 1，同时对 127.0.0.1/32 与 ::1/128 零误报。
