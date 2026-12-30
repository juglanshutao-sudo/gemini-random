# Prefect profiles.toml 工作流编排安全审计器

- **批次 / 槽位**：`20261231-gem-39h6` / `P06`
- **类别**：C（真实运维安全审计与协议调试工具）
- **入口文件**：`audit_prefect.py`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

基于 Python 标准库 tomllib 审计 Prefect profiles.toml 及服务配置，覆盖硬编码 API Key 与数据库密码、sslmode=disable、非回环明文 HTTP、跳过 TLS 校验、无鉴权 0.0.0.0 监听与弱基础认证凭据。

## 真实需求证据

数据工程团队普遍将 Prefect profiles.toml 用于多环境 API 凭据与数据库配置，提交明文 PREFECT_API_KEY、禁用 TLS 校验或公网暴露无鉴权 Server 端口是典型高危隐患。

## V3 评审修复与复验

V2 独立评审指出 auth_str 未豁免 ${...} 占位符及非 profiles 顶层表未递归审计（MINOR）；V3 已补齐环境变量占位豁免并覆盖任意顶层配置表，自测 4/4 通过。

## 权威参照

- [Prefect Docs — Settings and Profiles](https://docs.prefect.io/v3/develop/settings-and-profiles)
- [Prefect Docs — Self-Hosted Server Security](https://docs.prefect.io/v3/manage/self-host)
- [CIS Benchmarks — Application & Orchestrator Hardening](https://www.cisecurity.org/cis-benchmarks)
