# Teable .env 无代码数据库离线安全配置审计器

- **项目编号**：`teable-env-nocode-db-sec-auditor--gem92p7--p07`
- **批次号**：`20270101-gem-92p7`（槽位 `P07`）
- **分类**：C — 工程安全审计与开发者工具
- **入口文件**：`teable_sec_auditor.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

零依赖离线 CLI 审计工具，覆盖 Teable .env 的 8 条安全规则（TB-001 至 TB-008），严格使用 urlparse 主机名校验防止路径子串绕过，结合 parse_qs 校验 Postgres SSL 并检出异常 Redis URI。

## 真实需求证据

Teable 自托管部署涉及 SECRET_KEY、PRISMA_DATABASE_URL、Redis 缓存与 MinIO/S3 对象存储多项敏感配置，生产环境常见明文 HTTP 对象存储与无密码远程 Redis，亟需本地化配置合规校验。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据独立评审（NEEDS_FIX）修复 TB-007 子串绕过漏洞（改用 urlparse hostname 校验，成功拦截 http://evil.com/localhost/bucket）、新增引号感知注释剥离、parse_qs 校验 sslmode、TB-004/005 ValueError 告警与 ${VAR} 占位符豁免，自测 8/8 命中、安全配置 0 误报（score=100）。

## 真实权威参照

- [Teable Docs — Self-Hosting Environment Variables Reference](https://help.teable.io/en/deploy/environment-variables)
- [Prisma Docs — PostgreSQL Connection URL & SSL Parameters](https://www.prisma.io/docs/orm/overview/databases/postgresql)
- [Redis Security — AUTH & TLS Encryption Best Practices](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)
