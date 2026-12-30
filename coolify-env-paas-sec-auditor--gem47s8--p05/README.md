# Coolify 自托管 PaaS 平台 .env 生产安全配置审计器

- **项目编号**：`coolify-env-paas-sec-auditor--gem47s8--p05`（Batch `20261231-gem-47s8` · P05）
- **类别**：C — 云原生与 HTTP 协议生产安全审计工具（含真实需求证据）
- **入口文件**：`audit_coolify.py`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

面向自托管 Coolify PaaS 的 .env 安全审计 CLI，覆盖 APP_KEY 32B 熵、APP_DEBUG、APP_URL HTTPS、远程数据库强 SSL、Redis/Pusher 凭据与跨键密钥复用检测。

## V3 迭代与评审修复

V3 按独立评审补齐裸 IPv6 地址解析（ipaddress 回退）、无引号行内注释剥离与畸形 URL 异常防护，自测 100% 通过。

## 权威参照

- [Coolify Documentation: Self-Hosting Installation](https://coolify.io/docs/installation)
- [Coolify GitHub Repository](https://github.com/coollabsio/coolify)
- [OWASP Configuration & Deployment Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
