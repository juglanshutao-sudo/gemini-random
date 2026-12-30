# Strapi 无头 CMS .env 生产安全配置审计器

- **项目编号**：`strapi-env-cms-sec-auditor--gem46r7--p05`（批次 `20261231-gem-46r7` · 槽位 `P05`）
- **分类**：C · 真实运维安全配置审计器与 Web 协议调试器
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`audit_strapi.py`

## 项目概述

离线审计 Strapi 生产 .env 配置的 7 项高危风险（APP_KEYS 重复/弱口令、JWT/Salt 复用、NODE_ENV、SQLite、远程 DB SSL、明文 PUBLIC_URL 与通配 CORS）。

## V3 独立评审修复记录

V3 增加 APP_KEYS 内部去重检查、远程 DATABASE_URL 强制显式 sslmode 要求与 with 上下文安全文件读取（vuln=7, hardened=0）。

## 权威参照（References）

- [Strapi Docs: Environment Variables & Security](https://docs.strapi.io/dev-docs/configurations/environment)
- [OWASP Cheat Sheet: Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [CIS Controls: Secure Configuration of Enterprise Assets](https://www.cisecurity.org/controls/secure-configuration-of-enterprise-assets)
