# Twenty 开源 CRM .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-50v2` / `P07`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_twenty.py`

## 简介
面向 Twenty 开源 CRM 生产部署的离线 .env 安全审计工具，核查 APP_SECRET、NODE_ENV、SERVER_URL、PG_DATABASE_URL sslmode 白名单、REDIS_URL 强口令、IS_SIGN_UP_DISABLED、DEBUG_MODE 及 S3 密钥与端点 HTTPS。

## V3 独立评审修复与复验
补齐 Redis >=12 位强口令校验与 STORAGE_S3_ENDPOINT 明文 http:// 规则（TWNT-010），收敛弱密钥子串并移除死代码。

## 权威参照
- [Twenty CRM Documentation — Self-Hosting Environment Variables](https://twenty.com/developers/self-hosting/setup)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
