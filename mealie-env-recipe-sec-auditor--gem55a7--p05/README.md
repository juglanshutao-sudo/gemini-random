# Mealie 自托管食谱服务 .env 安全配置审计器

- **项目 ID**：`mealie-env-recipe-sec-auditor--gem55a7--p05`
- **批次号**：`20261231-gem-55a7`（槽位 `P05`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_mealie.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

零外部依赖 Python CLI，离线静态审计 Mealie 生产 .env 的 8 类核心安全项（公开注册、明文 HTTP、弱 PG 密码、SMTP 无 TLS、未限组 OIDC、暴露 API_DOCS、超长/非法 TOKEN_TIME、DEBUG 日志），内置自测不安全样本 8 项命中、加固样本 0 误报。

## 真实需求证据

Mealie 官方自托管部署指南与 GitHub Discussions 频繁报告开放注册 (ALLOW_SIGNUP=true)、明文 HTTP BASE_URL、弱 PostgreSQL 口令、未受限 OIDC 注册及暴露 Swagger API_DOCS 等生产安全风险。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：修复 parse_env 带引号值的行尾注释剥离顺序（避免误吞引号外注释）、兼容 DB_ENGINE=postgresql 别名、补充 TOKEN_TIME<=0 校验并新增回归测试用例，自测通过 (insecure=8, hardened=0)。

## 权威参照（≥ 3 项）

- [Mealie Documentation — Backend Environment Variables & Security](https://docs.mealie.io/documentation/getting-started/installation/backend-config/)
- [OWASP Configuration & Deployment Management Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [CIS Docker Benchmark — Secrets & Environment Hardening](https://www.cisecurity.org/benchmark/docker)
