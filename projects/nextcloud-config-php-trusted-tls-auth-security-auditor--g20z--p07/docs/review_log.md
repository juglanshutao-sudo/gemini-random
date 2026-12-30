# Review & Remediation Log — P07 (nextcloud-config-php-trusted-tls-auth-security-auditor--g20z--p07)

- **Batch**: `20261230-g20z`
- **Review Coverage**: 1 independent adversarial reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 编写引号感知的 _strip_php_comments 词法剥离器，修复含 // 密码误报与 # 注释含 ] 导致的 trusted_domains 截断。
- 扩展 trusted_domains 通配检测（*.domain / :: / ::ffff:0.0.0.0）、支持 PHP 1/'1' 布尔并新增 overwrite.cli.url 与 auth.bruteforce.protection.enabled 规则。

## Post-Remediation Verification

V2 红队整改后单元测试全通，修复 'Abcdef//123456789' 强口令被 // 正则截断的误报与 # 注释含 ] 截断 trusted_domains 的漏洞，精准拦截 *.example.com、PHP 真值 1/'1'、明文 overwrite.cli.url 与禁用防爆破配置。
