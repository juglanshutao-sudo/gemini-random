# CrowdSec 协作式入侵防御引擎 `config.yaml` 离线安全审计器

- **项目编号**：`crowdsec-yaml-ids-sec-auditor--gem88k3--p06`
- **所属批次**：`20270101-gem-88k3` (`P06`)
- **类别**：C — 离线安全配置审计与协议调试工具
- **入口文件**：`audit_crowdsec.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

面向 CrowdSec LAPI/Agent 部署的离线 YAML 安全审计器，内置 CS-001 至 CS-011 共 11 条规则（非回环/IPv6 通配符 LAPI 缺 TLS、mTLS CA/OU 缺失、Prometheus 指标公网暴露、数据库弱口令/SQLite WAL、检测服务关闭、CAPI/profiles 缺失、root 运行插件与全局 force_simulation）。自测全通过（10 项检出，加固样例 100 分）。

## 真实需求证据

真实需求证据：CrowdSec 在多机部署中常需跨主机开放 LAPI 8080 端口与 Prometheus 指标端口，若遗漏 TLS/mTLS、误留 force_simulation: true 或以 root 运行通知插件，将直接导致封禁策略失效或提权面暴露。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：修复独立安全评审发现的 CRITICAL 漏洞：重写主机解析函数，使 CS-001/CS-003 严格拦截 IPv6 通配符 [::]:8080 与所有非回环 IP（如 10.0.0.5:8080）；修复 config_paths: null 及非字典 YAML 崩溃问题；将 force_simulation 独立编号为 CS-011 并独立于 simulation_path 触发；补充 CLI 异常处理。

## 权威参考（≥3）

- [CrowdSec Official Documentation — Configuration Reference (config.yaml)](https://docs.crowdsec.net/docs/configuration/crowdsec_configuration/)
- [CrowdSec Local API (LAPI) TLS & Mutual TLS Hardening Guide](https://docs.crowdsec.net/docs/local_api/tls_auth/)
- [CIS Linux Benchmark & Network Intrusion Detection Hardening Practices](https://www.cisecurity.org/cis-benchmarks)
