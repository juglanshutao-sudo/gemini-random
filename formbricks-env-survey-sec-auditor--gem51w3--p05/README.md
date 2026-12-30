# Formbricks 开源问卷平台 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-51w3` / `P05`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_formbricks.py`

## 简介
面向自托管 Formbricks 问卷平台的离线 .env 安全审计工具，核查 NEXTAUTH_SECRET、ENCRYPTION_KEY、CRON_SECRET、WEBAPP_URL HTTPS、PostgreSQL sslmode 白名单、Redis TLS/强口令、公开注册开关与 SMTP TLS。

## V3 独立评审修复与复验
修复独立评审 #2 检出的 [HIGH] FBRK-008 默认开放注册漏报（移除对 PASSWORD_RESET_DISABLED==0 的多余前提），强化弱口令子串检测并改用 with 上下文管理文件句柄。

## 权威参照
- [Formbricks Docs — Environment Variables](https://formbricks.com/docs/self-hosting/configuration/environment-variables)
- [PostgreSQL Docs — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Management_Cheat_Sheet.html)
