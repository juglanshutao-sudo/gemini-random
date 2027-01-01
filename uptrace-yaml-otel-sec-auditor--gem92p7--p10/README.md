# Uptrace YAML OpenTelemetry APM 离线安全配置审计器

- **项目编号**：`uptrace-yaml-otel-sec-auditor--gem92p7--p10`
- **批次号**：`20270101-gem-92p7`（槽位 `P10`）
- **分类**：C — 工程安全审计与开发者工具
- **入口文件**：`uptrace_sec_auditor.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

零依赖离线 CLI 审计工具，覆盖 Uptrace uptrace.yml 的 8 条安全规则（UPT-001 至 UPT-008），支持引号感知行内注释剥离、Postgres sslmode 与 ClickHouse secure=true/https:// 双引擎 TLS 校验及 IPv6 [::]: 监听检出。

## 真实需求证据

Uptrace 开源 OpenTelemetry APM 平台在 uptrace.yml 中同时管理 secret_key、OTel 摄入 token、Postgres 与 ClickHouse DSN，社区默认示例常包含 project1_secret_token 与未加密 DSN，需在交付前离线静态扫描。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据独立评审（NEEDS_FIX）修复引号感知注释剥离、在 UPT-005 中补齐 ClickHouse 远程明文 DSN 校验与 parse_qs 解析及 ValueError 告警、在 UPT-004 纳入 [::]:、并在 UPT-001/002/008 豁免 ${VAR} 占位符，回归自测全项命中、安全配置 0 误报（score=100）。

## 真实权威参照

- [Uptrace Docs — Configuration Reference (uptrace.yml)](https://uptrace.dev/get/deploy/uptrace-config.html)
- [OpenTelemetry — Collector & Backend Security Best Practices](https://opentelemetry.io/docs/security/)
- [ClickHouse Docs — TLS/SSL & Native Protocol Encryption](https://clickhouse.com/docs/en/guides/sre/configuring-ssl)
