# Penpot 开源设计协作平台 .env 生产安全配置审计 CLI

- **批次 / 槽位**：`20261231-gem-50v2` / `P06`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`audit_penpot.py`

## 简介
面向自托管 Penpot 设计协作平台的离线 .env 安全审计工具，核查 PENPOT_SECRET_KEY、PENPOT_PUBLIC_URI、PostgreSQL sslmode 白名单、Redis TLS/口令、PENPOT_FLAGS 注册与 Cookie 标志位及遥测配置。

## V3 独立评审修复与复验
按空格分词并按末位覆盖语义解析 PENPOT_FLAGS，复用 db_pw_weak()，对齐密钥长度提示文案并清理死代码。

## 权威参照
- [Penpot Self-Hosting Guide — Configuration Flags & Env Vars](https://help.penpot.app/technical-guide/configuration/)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
