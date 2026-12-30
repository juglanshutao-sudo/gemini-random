# Temporal Server config.yaml 工作流引擎安全审计器

- **项目 ID**：`temporal-yaml-workflow-sec-auditor--gem38g5--p10`
- **所属批次**：`20261231-gem-38g5`（槽位 `P10`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_temporal.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
审计分布式持久化工作流引擎 Temporal Server config.yaml，检测缺失 internode/frontend TLS、关闭 mTLS requireClientAuth、默认 noopAuthorizer/noopClaimMapper、通配符 RPC 监听及硬编码数据库密码等 7 类风险。

## 真实需求证据
Temporal 集群编排支付、履约等核心长周期业务工作流，默认 noopAuthorizer 与明文 gRPC 前端是云原生微服务的典型高危配置面。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出 TMP-NET-01 漏检 [::] 与带端口通配地址、引号键未去引号及反斜杠转义缺陷；V3 全部修复并通过对抗自测（insecure=7, hardened=0）。

## 权威参照
- [Temporal Docs — Security Model, TLS & mTLS](https://docs.temporal.io/security)
- [Temporal Docs — Self-Hosted Production Configuration](https://docs.temporal.io/references/configuration)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
