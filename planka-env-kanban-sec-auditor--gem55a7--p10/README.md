# Planka 自托管看板服务 .env 安全配置审计器

- **项目 ID**：`planka-env-kanban-sec-auditor--gem55a7--p10`
- **批次号**：`20261231-gem-55a7`（槽位 `P10`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_planka.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

零依赖 Python CLI，离线静态审计 Planka .env 的 7 类安全配置（弱/默认 SECRET_KEY、明文 HTTP BASE_URL、TRUST_PROXY 通配、残留默认管理员口令、弱 DATABASE_URL 密码、远程数据库 sslmode=disable、OIDC_DEBUG 开关），自测不安全样本 7 项命中、加固样本 0 误报。

## 真实需求证据

Planka 官方 Docker Compose 模板自带占位 SECRET_KEY=notsecretkey 与演示管理员口令，社区部署中高频出现未替换密钥、TRUST_PROXY=true 通配信任、远程数据库关闭 SSL 与开启 OIDC_DEBUG 泄漏令牌等问题。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：修复 parse_env 引号值行尾注释解析、移除重复的 OIDC_DEBUG 分支、统一弱口令字典校验 DEFAULT_ADMIN_PASSWORD 并在 DATABASE_URL 密码中强制 ≥12 字符长度，自测通过 (insecure=7, hardened=0)。

## 权威参照（≥ 3 项）

- [Planka Documentation — Configuration & Environment Variables](https://docs.planka.cloud/docs/configuration/environment-variables/)
- [Planka GitHub — docker-compose.yml Official Deployment Reference](https://github.com/plankanban/planka/blob/master/docker-compose.yml)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
