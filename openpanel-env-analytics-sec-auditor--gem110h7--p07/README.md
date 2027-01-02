# OpenPanel 自托管产品分析平台 .env 安全配置审计器

- **项目 ID**: `openpanel-env-analytics-sec-auditor--gem110h7--p07`
- **批次**: `20270102-gem-110h7`（槽位 `P07`，类别 `C · 真实需求安全审计与工程排障`）
- **入口文件**: `audit_openpanel.py`
- **探索研发项目**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

面向 OpenPanel（PostgreSQL + ClickHouse + Redis 自托管产品分析平台）的离线 .env 安全配置审计 CLI（9 条规则 OP-001~OP-009），覆盖 COOKIE_SECRET、PostgreSQL/ClickHouse/Redis 远端 TLS 与强口令校验、API/Dashboard HTTPS 及 ALLOW_REGISTRATION；自测 10/0 全绿。

## 真实需求证据

真实需求证据：OpenPanel 自托管栈同时串联 PostgreSQL、ClickHouse 与 Redis 三大存储组件，社区部署常见 ClickHouse 8123 明文无密、Redis 裸连或 ALLOW_REGISTRATION=true 未关闭等真实生产安全隐患。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：升级引号感知注释解析；对畸形 DATABASE_URL/CLICKHOUSE_URL/REDIS_URL/NEXT_PUBLIC_*_URL 统一告警；新增 ClickHouse 与 Redis 密码弱口令熵值检测（is_weak_secret, min_len=12），自测 10/0 PASS。

## 权威参照（≥3）

- [OpenPanel Official Docs: Self-Hosting Guide](https://openpanel.dev/docs/self-hosting)
- [OpenPanel GitHub Repository (Openpanel-dev/openpanel)](https://github.com/Openpanel-dev/openpanel)
- [ClickHouse Security Hardening Documentation](https://clickhouse.com/docs/en/operations/security-hardening)
