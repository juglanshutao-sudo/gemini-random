# AppFlowy Cloud 开源协作空间 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-51w3` / `P06`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_appflowy.py`

## 简介
面向自托管 AppFlowy Cloud 的离线 .env 安全审计工具，检测 GOTRUE_JWT_SECRET、GOTRUE_ADMIN_PASSWORD、APPFLOWY_WEB_URL、PostgreSQL sslmode 白名单、Redis TLS/强口令、S3/MinIO 密钥与 HTTPS 端点及注册开关。

## V3 独立评审修复与复验
将 APFL-008 升级为强制校验 APPFLOWY_S3_MINIO_URL 以 https:// 开头（拦截缺失与明文地址），并对自测 URL 密码中的 @ 做百分号编码。

## 权威参照
- [AppFlowy Cloud Self-Hosting Documentation](https://docs.appflowy.io/docs/guides/appflowy/self-hosting-appflowy)
- [PostgreSQL Docs — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
