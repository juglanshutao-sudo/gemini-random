# Keila .env 自托管邮件通讯平台配置安全审计器

- **批次与槽位**：`20270101-gem-76y1` / `P10`
- **类别**：C（自托管与DevSecOps配置安全审计）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

离线审计 Keila 环境变量配置的 Python 安全工具（KLA-001~KLA-010），覆盖 Phoenix SECRET_KEY_BASE、管理员弱口令、开放注册、数据库 TLS、SMTP 明文传输、CAPTCHA 防刷与发信域名校验。

## 真实需求证据

自托管 Keila 邮件通讯平台若未配置高强度 SECRET_KEY_BASE、未关闭公开注册或未启用远程 PostgreSQL/SMTP TLS，将直接引发账号接管、订阅者数据泄漏与发信域信誉被滥用。

## 验证与复验结果

audit_keila.py --self-test PASS（insecure=10, hardened=0, malformed=1），V3 回归测试确认 sslmode=prefer、仅设 MAILER_SMTP_HOST 无 TLS、以及 sub.example.com 均被准确告警。

## V3 独立评审修复记录

响应独立评审建议：(1) KLA-005 改用 parse_qs 严格校验 sslmode∈{require,verify-ca,verify-full}；(2) KLA-006 覆盖仅配置远程 MAILER_SMTP_HOST 而未开 SSL/STARTTLS 的遗漏场景；(3) KLA-010 扩展拦截 .example.com 子域。

## 权威参照（≥3）

- [Keila Official Self-Hosting & Configuration Docs](https://www.keila.io/docs/configuration)
- [Phoenix Framework Deployment Security (SECRET_KEY_BASE)](https://hexdocs.pm/phoenix/deployment.html)
- [RFC 8314: Cleartext Considered Obsolete — Use of TLS for Email](https://datatracker.ietf.org/doc/html/rfc8314)
