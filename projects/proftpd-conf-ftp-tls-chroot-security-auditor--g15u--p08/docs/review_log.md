# Review & Remediation Log — P08 (proftpd-conf-ftp-tls-chroot-security-auditor--g15u--p08)

- **Batch**: `20261230-g15u`
- **Review Coverage**: 1 independent red-team reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 HIGH 误报：TLSProtocol 改为逐词元检查并忽略 -/! 否定项，避免合规加固配置在 CI 中误败。
- 修复 CRITICAL 作用域绕过：按 global 与各 <VirtualHost> 独立追踪 TLSEngine/DefaultRoot，拦截 VirtualHost 内关闭 TLS 及 TLSRequired auth/ctrl/data 半加密。
- 使用 posixpath.normpath 封堵 DefaultRoot /var/.. 绕过，将 <Limit> 升级为嵌套深度计数并覆盖 ALL/RNFR/RNTO/SITE_CHMOD，补齐静态 RULE_CATALOG 与 CLI/SARIF 测试。

## Post-Remediation Verification

通过红队测试与 SARIF 2.1.0 验证：精准检出 DefaultRoot /var/..、TLSRequired auth 半加密、<VirtualHost> 内 TLSEngine off、!aNULL+RC4 弱套件与匿名 <Limit ALL> AllowAll；加固配置 TLSProtocol ALL -SSLv2 -SSLv3 -TLSv1 -TLSv1.1 彻底消除误报。
