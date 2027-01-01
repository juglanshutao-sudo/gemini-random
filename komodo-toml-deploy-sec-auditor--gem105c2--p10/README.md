# Komodo 自托管容器编排服务（core/periphery TOML）安全审计器

- **项目编号**: `komodo-toml-deploy-sec-auditor--gem105c2--p10`
- **批次**: `20270102-gem-105c2`（槽位 `P10`）
- **分类**: C · 安全配置审计与协议调试
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

基于 Python tomllib 与离线 HTML TOML 解析器的 Komodo 安全审计器（KM-000 至 KM-007）；V3 升级 HTML 解析器支持单/双引号、注释剥离、数组语法校验（KM-000）与完整弱口令集，与 Python tomllib 实现严格一致。

## 真实需求证据

自托管容器与构建编排平台 Komodo 的 Core/Periphery TOML 配置若使用弱 passkey/jwt_secret、关闭 ssl_enabled、放开 allowed_ips=0.0.0.0/0 或启用 transparent_mode/enable_new_users，将直接导致节点接管与未授权部署（对应 Komodo 官方安全部署文档）。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 B（NEEDS_FIX）：指出 HTML 端正则解析无法忽略注释行、不支持单引号字符串、未检测未闭合数组（KM-000）且弱密钥集缺少 123456/default。
4. **V3**: HTML 端重写为转义感知注释剥离 + 结构化 parseSimpleToml（支持单/双引号、多行数组与 KM-000 语法报错）并同步完整 WEAK_SECRETS；Python 3/3 单测与 Node VM 验证通过。

## 权威参照（≥ 3 项）

- [Komodo Official Documentation — Core & Periphery Configuration](https://komo.do/docs/setup/advanced)
- [TOML v1.0.0 Specification](https://toml.io/en/v1.0.0)
- [CIS Docker Benchmark — Daemon & Orchestrator Hardening](https://www.cisecurity.org/benchmark/docker)
