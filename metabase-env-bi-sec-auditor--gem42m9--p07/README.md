# Metabase BI .env 生产安全配置审计器

- **项目编号**：`metabase-env-bi-sec-auditor--gem42m9--p07`（批次 `20261231-gem-42m9` / 槽位 `P07`）
- **分类**：`C` — 真实运维安全与Web协议审计工具
- **入口文件**：`audit_metabase.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目简介

审计 Metabase 自托管 BI 实例环境变量，检测默认嵌入式 H2、缺失加密密钥、明文站点 URL、公开分享及 URI 内嵌明文密码。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #2 MAJOR 意见修复 MB_DB_CONNECTION_URI 指定 PostgreSQL/MySQL 时 MB-004 误报，并补充 URI 内嵌明文密码审计（MB-003）。

## 权威参考资料

- [Metabase Docs — Environment Variables](https://www.metabase.com/docs/latest/configuring-metabase/environment-variables)
- [Metabase Docs — Encrypting Database Connection Details](https://www.metabase.com/docs/latest/databases/encrypting-details-at-rest)
- [Metabase Docs — Migrating from H2 to Production DB](https://www.metabase.com/docs/latest/installation-and-operation/migrating-from-h2)
