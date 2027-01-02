# Review & Remediation Log — P05 (postfix-main-cf-smtp-tls-security-auditor--g13s--p05)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 1 independent red-team reviewer (Security CLI)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复开放中继字符串子串误判，改为严格 token 解析并同时审计 smtpd_relay_restrictions、smtpd_recipient_restrictions 与 mynetworks_style。
- 新增 TLS 协议下限（`>=TLSv1.1` 等）检查与 master.cf `-o` 参数覆盖审计能力。
- 补齐完整 SARIF 2.1.0 报告生成（`--format sarif`）、`--fail-on` 阈值控制与缺失文件规范错误退出码（2）。

## Post-Remediation Verification

全部 V2 安全规则与红队绕过用例测试 PASS：覆盖开放中继 token 精确匹配、TLS `>=TLSv1.1` / `none` / 弱协议检测、`mynetworks_style=subnet` 检测、`master.cf` `-o` 覆盖解析、SARIF 2.1.0 合法输出及缺失文件退出码 2 处理。
