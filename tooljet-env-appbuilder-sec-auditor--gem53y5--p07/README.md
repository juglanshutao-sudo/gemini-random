# ToolJet 自托管应用构建器 .env 安全审计器

- **项目编号**：`tooljet-env-appbuilder-sec-auditor--gem53y5--p07`（P07 / 批次 `20261231-gem-53y5`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **入口文件**：`audit_tooljet.py`
- **独立评审数**：1

## 项目摘要

审计自托管 ToolJet .env 配置中的 64-hex LOCKBOX_MASTER_KEY、SECRET_KEY_BASE、PostgreSQL 凭据与 SSL、HTTPS 宿主、公开注册与 ToolJet DB 密码强度（self-test 9/0）。

## 真实需求证据

ToolJet 官方自托管指南明确要求 64 位十六进制 LOCKBOX_MASTER_KEY 与高熵 SECRET_KEY_BASE，社区生产事故常源于保留模板占位符、关闭 PG_DB_SSL 与开放 DISABLE_SIGNUPS。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 B 意见：清理未使用导入 unquote 并将内部宿主白名单匹配改为大小写不敏感，重跑 --self-test 全通过（9/0）。

## 权威参照（≥ 3 项）

- [ToolJet Official Docs — Environment Variables](https://docs.tooljet.com/docs/setup/env-vars)
- [ToolJet GitHub Repository](https://github.com/ToolJet/ToolJet)
- [CIS Docker Benchmark Security Guidance](https://www.cisecurity.org/benchmark/docker)
