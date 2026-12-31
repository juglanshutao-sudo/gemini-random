# Baserow 自托管无代码平台 .env 安全审计器

- **项目 ID**：`baserow-env-nocode-sec-auditor--gem52x4--p05`
- **所属批次**：`20261231-gem-52x4`（槽位 `P05`）
- **类别**：C · 真实需求安全审计与协议调试工具
- **入口文件**：`audit_baserow.py`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

面向 Baserow 自托管部署的 9 项 .env 安全基线审计 CLI 工具，覆盖 SECRET_KEY、PostgreSQL/Redis 弱口令与 SSLMode、HTTPS 公开地址、ALLOWED_HOSTS 子域通配、DEBUG 泄露、开放注册与 SMTP TLS/SSL；--self-test 实测 insecure=9 / hardened=0。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：增强 parse_env 支持 export 前缀与行内 # 注释剥离，改用 urlparse 校验 HTTPS 公开地址，检测 *. / . 子域通配，移除 BSRW-007 提前 break，并在 BSRW-009 兼容 EMAIL_SMTP_USE_SSL=true。

## 权威参照

- [Baserow Docs — Configuring Baserow Environment Variables](https://baserow.io/docs/installation/configuration)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Cheat_Sheet.html)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
