# Appwrite 自托管 BaaS 平台 .env 生产安全配置审计器

- **项目编号**：`appwrite-env-baas-sec-auditor--gem47s8--p06`（Batch `20261231-gem-47s8` · P06）
- **类别**：C — 云原生与 HTTP 协议生产安全审计工具（含真实需求证据）
- **入口文件**：`audit_appwrite.py`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

面向自托管 Appwrite BaaS 的 .env 安全审计器，检测 _APP_OPENSSL_KEY_V1、强制 HTTPS、防滥用限流、MariaDB/Redis/Executor 强密码、远程 DB/SMTP TLS 及跨键复用。

## V3 迭代与评审修复

V3 按独立评审补齐裸 IPv6 解析、行内注释剥离、空 _APP_DB_ROOT_PASS 检测与远程 SMTP TLS 规则（APPWRITE-012）。

## 权威参照

- [Appwrite Docs: Environment Variables](https://appwrite.io/docs/advanced/self-hosting/environment-variables)
- [Appwrite Docs: Self-Hosting Production](https://appwrite.io/docs/advanced/self-hosting/production)
- [Appwrite GitHub Repository](https://github.com/appwrite/appwrite)
