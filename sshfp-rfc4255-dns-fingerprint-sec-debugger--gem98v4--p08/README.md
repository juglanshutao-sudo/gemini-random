# SSHFP (RFC 4255 / 6594 / 7479) DNS 主机指纹记录离线安全调试器

- **项目编号**：`sshfp-rfc4255-dns-fingerprint-sec-debugger--gem98v4--p08`（批次 `20270101-gem-98v4` / 槽位 `P08`）
- **类别**：`C` — 真实生态配置与协议离线安全审计工具
- **入口文件**：`index.html`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **真实需求证据**：真实需求证据：OpenSSH 运维启用 VerifyHostKeyDNS 时，DNS 区域中残留废弃 DSA/SHA-1 记录或长度错误的十六进制指纹极易导致静默降级或校验失败。

## 简介与核心结果

纯前端离线 DNS SSHFP 记录解析与安全合规审计调试器，依据 RFC 4255/6594/7479/8709 检测 SSHFP-000~SSHFP-010（空区域、畸形/非数字算法码、已废弃 DSA/SHA-1、十六进制长度不符、重复 RR、缺 Ed25519/SHA-256 与未启用 DNSSEC 风险）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应独立评审 #1（Reviewer B）：新增 escapeHtml() 彻底消除 renderAudit 中 innerHTML 的 DOM XSS 漏洞；parseSshfpLine 严格用 /^\d+$/ 校验算法与指纹类型码；auditSshfpZone 按小写统一规范化主机名；空输入触发 SSHFP-000 警告而非满分；Node VM 回归测试全通过。

## 真实权威参照

- [IETF RFC 4255: Using DNS to Securely Publish Secure Shell (SSH) Key Fingerprints](https://datatracker.ietf.org/doc/html/rfc4255)
- [IETF RFC 6594 & RFC 7479: ECDSA/SHA-256 and Ed25519 SSHFP Resource Records](https://datatracker.ietf.org/doc/html/rfc7479)
- [IANA DNS SSHFP RR Parameters Registry](https://www.iana.org/assignments/dns-sshfp-rr-parameters/dns-sshfp-rr-parameters.xhtml)
