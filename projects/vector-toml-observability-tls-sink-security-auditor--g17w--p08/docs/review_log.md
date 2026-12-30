# Review & Remediation Log — P08 (vector-toml-observability-tls-sink-security-auditor--g17w--p08)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 1 independent adversarial reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 用 urllib.parse.urlparse 替换子串匹配，封堵 http://127.0.0.1.evil.com 伪回环绕过。
- 基于 ipaddress 识别 [::0]:8686 / [::]:8686 等非回环 API 监听绑定。
- 新增 VECTOR-PATH-001 规则检测 file sink path 中的 {{ ... }} 模板注入（CVE-2026-77621）。

## Post-Remediation Verification

全部红队绕过与加固配置单测通过（2/2 OK），精准拦截 [::0]:8686、http://127.0.0.1.evil.com、file sink 模板路径遍历及硬编码 token。
