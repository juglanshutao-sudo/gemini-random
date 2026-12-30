# Mattermost config.json 静态安全审计器

- **批次 / 槽位**：`20261231-gem-39h6` / `P05`
- **类别**：C（真实运维安全审计与协议调试工具）
- **入口文件**：`audit_mattermost.py`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

零第三方依赖的 Mattermost config.json 安全审计器，支持 JSON 重复键（object_pairs_hook）检测、全网段回环识别（ipaddress）、TLS/SiteURL、数据库明文密码、加密盐值、通配 CORS 与开发调试开关审计。

## 真实需求证据

Mattermost 私有化部署常通过 config.json 管理数据库 DSN、AtRestEncryptKey、TLS 与开放注册策略，误配明文连接或开启 EnableDeveloper/EnableOpenServer 会直接导致会话劫持与数据泄露。

## V3 评审修复与复验

V2 独立评审指出非 dict 节崩溃、127.0.0.2 回环漏认及 bool 被视为 int（MINOR）；V3 已补齐 dict 类型保护、ipaddress.is_loopback 全网段判定与非 bool 整数校验，自测 4/4 通过。

## 权威参照

- [Mattermost Docs — Configuration Settings Reference](https://docs.mattermost.com/configure/configuration-settings.html)
- [Mattermost Security — Hardening & Deployment Guidelines](https://docs.mattermost.com/deploy/deployment-overview.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
