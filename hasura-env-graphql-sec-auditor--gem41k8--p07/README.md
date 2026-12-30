# Hasura GraphQL .env 安全配置审计器

- **项目 ID**：`hasura-env-graphql-sec-auditor--gem41k8--p07`
- **批次**：`20261231-gem-41k8`（槽位 `P07`）
- **分类**：C — 真实需求安全审计与协议诊断工具
- **入口文件**：`audit_hasura.py`
- **独立评审数**：1
## 简介

针对 Hasura GraphQL Engine 的 .env 静态安全审计 CLI，检测缺失/弱 ADMIN_SECRET、生产启用 Console 与 Dev Mode、逗号列表通配 CORS、未授权角色及内联明文数据库密码。

## 真实需求证据

Hasura 官方生产安全清单指出未配置 HASURA_GRAPHQL_ADMIN_SECRET、保留 ENABLE_CONSOLE/DEV_MODE 或通配 CORS 是 GraphQL 引擎高频高危误配。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `audit_hasura.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审发现逗号分隔 CORS 含 * 漏报及 DATABASE_URL 含 ${PG_PASS} 误报（MAJOR）；V3 改为拆分 CORS 列表检测通配符，并对连接串密码组做环境变量引用豁免，对抗回归与 --self-test 全通过。

## 权威参照

- [Hasura Docs — Securing the GraphQL Endpoint](https://hasura.io/docs/latest/security/securing-graphql-endpoint/)
- [Hasura Docs — GraphQL Engine Server Config Reference](https://hasura.io/docs/latest/deployment/graphql-engine-flags/reference/)
- [OWASP GraphQL Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)
