# Docmost 开源知识库 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-50v2` / `P05`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_docmost.py`

## 简介
针对开源企业 Wiki Docmost 自托管部署的离线 .env 安全审计工具，检测 APP_SECRET 熵值、APP_URL HTTPS、PostgreSQL 弱口令与 sslmode 白名单（拦截 prefer/allow/disable）、Redis 强口令认证及 S3/CORS/SMTP 明文配置。

## V3 独立评审修复与复验
移除未调用死代码 bad_cors_list()，收敛弱密钥子串规则避免误报，并为 REDIS_URL 补齐 >=12 字符强口令校验。

## 权威参照
- [Docmost Official Documentation — Configuration & Environment Variables](https://docmost.com/docs/installation/environment-variables)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Management_Cheat_Sheet.html)
