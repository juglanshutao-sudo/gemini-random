# Listmonk 开源邮件订阅平台 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-51w3` / `P07`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_listmonk.py`

## 简介
面向自托管 Listmonk 邮件系统的离线 .env 安全审计工具，核查默认管理员账号与强密码、0.0.0.0/[::] 通配监听、PostgreSQL 强口令与 ssl_mode 白名单、HTTPS 公开地址及 SMTP TLS/STARTTLS。

## V3 独立评审修复与复验
补齐 LMONK-003 对 IPv6 通配监听 [::]: 的检出，并使用 with 语句管理 CLI 文件读取。

## 权威参照
- [Listmonk Documentation — Configuration & Environment Variables](https://listmonk.app/docs/configuration/)
- [PostgreSQL Docs — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
