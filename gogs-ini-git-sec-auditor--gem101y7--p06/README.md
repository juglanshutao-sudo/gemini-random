# Gogs 自托管 Git 服务 (app.ini) 离线安全配置审计器

- **项目 ID**：`gogs-ini-git-sec-auditor--gem101y7--p06`
- **批次 / 槽位**：`20270102-gem-101y7` / `P06`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`audit_gogs.py`
- **独立评审人数**：1 名
- **真实需求证据**：基于真实开源自托管运维/安全配置误配痛点与官方文档加固清单构建。

## 项目简介

面向自托管 Gogs Git 服务的离线 app.ini 安全配置审计器，覆盖 INSTALL_LOCK、SECRET_KEY 熵值、COOKIE_SECURE、公开注册、明文 HTTP、Webhook TLS 校验与反代认证头等 9 条规则。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，启用 ConfigParser 行内注释支持（#/;），改用 urlparse 精确校验回环主机封堵 http://evil-localhost.com 绕过，新增 SECRET_KEY 低熵检查与 GOGS-009 反代认证头检查。

## 权威参照（≥3）

- [Gogs Official Configuration Cheat Sheet (app.ini)](https://gogs.io/docs/advanced/configuration_cheat_sheet)
- [Gogs Security Advisories (GitHub)](https://github.com/gogs/gogs/security/advisories)
- [CIS Controls & Self-Hosted Git Hardening Principles](https://www.cisecurity.org/controls)
