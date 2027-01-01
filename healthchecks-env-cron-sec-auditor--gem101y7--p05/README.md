# Healthchecks 自托管 Cron 监控系统 (.env) 离线安全配置审计器

- **项目 ID**：`healthchecks-env-cron-sec-auditor--gem101y7--p05`
- **批次 / 槽位**：`20270102-gem-101y7` / `P05`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`audit_healthchecks.py`
- **独立评审人数**：1 名
- **真实需求证据**：基于真实开源自托管运维/安全配置误配痛点与官方文档加固清单构建。

## 项目简介

面向自托管 Healthchecks（Django Cron 监控）的离线 .env 安全配置审计器，检测 DEBUG、弱/低熵 SECRET_KEY、通配 ALLOWED_HOSTS、明文 SITE_ROOT、公开注册及 SMTP TLS 缺失（8 条规则）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，支持 export 前缀与行内 # 注释解析，改用 urllib.parse.urlparse 封堵 http://localhost.evil.com 回环绕过，并新增 SECRET_KEY 低熵字符检测与 OSError 异常处理。

## 权威参照（≥3）

- [Healthchecks Official Self-Hosting Configuration Docs](https://healthchecks.io/docs/self_hosted_configuration/)
- [Django Deployment Checklist (Security Settings)](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Cheat_Sheet.html)
