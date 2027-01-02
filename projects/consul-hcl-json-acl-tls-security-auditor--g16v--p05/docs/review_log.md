# Review & Remediation Log — P05 (consul-hcl-json-acl-tls-security-auditor--g16v--p05)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Security CLI Red-Team)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增内置递归下降 HCL 解析器，消除 V1 遇到真实 .hcl 配置直接报解析失败并跳过全部安全规则的 P0 缺陷。
- 引入严格 _is_true() 解析防御字符串 'false' 绕过，修复非 dict 嵌套导致 AttributeError 崩溃。
- 支持多地址 client_addr 拆分与 addresses.http 联检，新增 tls_min_version 弱协议与 Base64 32 字节 Gossip 密钥强度校验。

## Post-Remediation Verification

全部红队绕过与加固单测通过（2/2 OK），支持 HCL/JSON 双格式与 SARIF 2.1.0 输出，零崩溃处理 tls.internal_rpc: null 等畸形嵌套。
