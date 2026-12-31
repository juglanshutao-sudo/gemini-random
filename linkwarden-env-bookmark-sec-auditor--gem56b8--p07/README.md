# Linkwarden 自托管书签归档服务 .env 安全配置审计器

- **项目 ID**：`linkwarden-env-bookmark-sec-auditor--gem56b8--p07`
- **批次号**：`20261231-gem-56b8`（槽位 `P07`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_linkwarden.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

零依赖 Python CLI，离线审计 Linkwarden .env 的 7 类安全配置（弱 NEXTAUTH_SECRET、明文 HTTP NEXTAUTH_URL、未禁用公开注册、弱数据库密码、远程库缺少/禁用 TLS sslmode、弱 MEILI_MASTER_KEY、IGNORE_HTTPS_ERRORS），自测通过（7/0）。

## 真实需求证据

Linkwarden 官方自托管部署指南强调必须替换默认 VERY_SENSITIVE_SECRET、关闭公开注册（NEXT_PUBLIC_DISABLE_REGISTRATION=true）、加固远程 PostgreSQL SSL 与 Meilisearch 主密钥及禁止忽略归档 TLS 错误。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：远程 DATABASE_URL 未显式指定 require/verify-ca/verify-full sslmode 时同样告警、为 urlparse 增加异常捕获防止未编码口令崩溃并规范 export 空白解析，自测通过（7/0）。

## 权威参照（≥ 3 项）

- [Linkwarden Documentation — Self-Hosting & Environment Variables](https://docs.linkwarden.app/self-hosting/installation)
- [NextAuth.js Documentation — Deployment & NEXTAUTH_SECRET](https://next-auth.js.org/configuration/options#secret)
- [PostgreSQL Documentation — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
