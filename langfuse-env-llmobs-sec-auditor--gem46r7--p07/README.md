# Langfuse LLM 可观测性平台 .env 生产安全配置审计器

- **项目编号**：`langfuse-env-llmobs-sec-auditor--gem46r7--p07`（批次 `20261231-gem-46r7` · 槽位 `P07`）
- **分类**：C · 真实运维安全配置审计器与 Web 协议调试器
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`audit_langfuse.py`

## 项目概述

离线审计 Langfuse 生产 .env 的 7 项安全配置（NEXTAUTH_SECRET、SALT 复用、64 位十六进制 256-bit ENCRYPTION_KEY、明文 URL、远程 DB SSL、开放注册与 ClickHouse/Redis 口令）。

## V3 独立评审修复记录

V3 增加 SALT 与 NEXTAUTH_SECRET 复用检查、urlparse 异常防护及远程 DB 强 sslmode 校验（vuln=7, hardened=0）。

## 权威参照（References）

- [Langfuse Docs: Self-Hosting Environment Variables](https://langfuse.com/self-hosting/configuration)
- [NextAuth.js Security Configuration Guide](https://next-auth.js.org/configuration/options#secret)
- [NIST SP 800-57: Key Management Recommendations](https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final)
