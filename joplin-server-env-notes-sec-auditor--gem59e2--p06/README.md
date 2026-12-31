# Joplin Server 自托管笔记同步 .env 安全配置审计器

- **项目 ID**：`joplin-server-env-notes-sec-auditor--gem59e2--p06`
- **所属批次**：`20261231-gem-59e2`（P06）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_joplin.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

零依赖 Python CLI，离线审计 Joplin Server 自托管 `.env` 配置（10 条规则 `JOP-001`~`JOP-010`），检查 `APP_BASE_URL` HTTPS 合规、PostgreSQL 弱口令与远程 `PGSSLMODE`、公开注册开关、时钟偏移防护、SMTP TLS 白名单、S3 存储密钥强度与调试日志级别。

## 真实需求证据

Joplin Server 自托管社区与官方 README 常见配置陷阱包括沿用示例中的默认 PostgreSQL 密码 `joplin`、忘记关闭 `SIGNUP_ENABLED`、远程数据库未强制 `PGSSLMODE=require/verify-full` 以及 `STORAGE_DRIVER` 中明文写入弱 S3 SecretAccessKey。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS_WITH_FIXES：建议拆分普通主机与数据库容器主机判断、将 `JOP-006` 改为 `drift <= 0 or drift > 60000`、`JOP-007` 改为 `starttls/tls` 白名单校验、并对 `STORAGE_DRIVER` 的 S3 密钥匹配启用大小写不敏感正则。
- **V3**：拆分 `is_local_host()` 与 `is_local_db_host()`，收紧 `JOP-001`/`JOP-006`/`JOP-007`/`JOP-009` 规则；复跑 `--self-test` 全通过（bad_findings=9, ok_score=100）。

## 权威参照（≥ 3 项）

- [Joplin Server Official Docker Documentation](https://github.com/laurent22/joplin/blob/dev/packages/server/README.md)
- [PostgreSQL Docs — libpq SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
- [OWASP Application Configuration Security Guide](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
