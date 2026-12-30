# Logto 开源 OIDC/IAM 平台 .env 生产安全配置审计器

- **项目编号**：`logto-env-iam-sec-auditor--gem47s8--p07`（Batch `20261231-gem-47s8` · P07）
- **类别**：C — 云原生与 HTTP 协议生产安全审计工具（含真实需求证据）
- **入口文件**：`audit_logto.py`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

面向开源 Logto OIDC/IAM 平台的 .env 安全审计器，检查 NODE_ENV、ENDPOINT/ADMIN_ENDPOINT HTTPS、TRUST_PROXY_HEADER、DB_URL/REDIS_URL 强凭据与 TLS、本地管理禁用及跨键复用。

## V3 迭代与评审修复

V3 按独立评审修复 HTTPS 协议大小写绕过、补齐畸形 URL 异常捕获与行内注释剥离，并同步清理文档说明。

## 权威参照

- [Logto Docs: Configuration & Environment Variables](https://docs.logto.io/docs/recipes/deployment/)
- [Logto GitHub Repository](https://github.com/logto-io/logto)
- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
