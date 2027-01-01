# Redpanda (redpanda.yaml) 分布式流代理安全配置审计器

- **项目 ID**：`redpanda-yaml-broker-sec-auditor--gem94r9--p05`
- **批次**：`20270101-gem-94r9`（槽位 `P05` / 分类 `C - 安全配置审计与协议离线安全调试器`）
- **入口文件**：`audit_redpanda.py`
- **独立评审数**：1 名
- **真实需求证据**：Redpanda 生产集群在默认配置下未启用 SASL/TLS 与 Admin API 鉴权，云原生运维团队在 CI/CD 与 GitOps 阶段常需离线检测 redpanda.yaml 的明文监听、匿名访问与缺失 mTLS 风险。

## 项目简介

纯离线 Python CLI 工具，面向 Redpanda 代理配置文件 redpanda.yaml 执行 10 项 CWE 映射安全规则审计（Kafka/RPC/Admin/Schema Registry TLS、SASL、superuser、开发者模式与外部通配绑定），内置 --self-test（漏洞配置 10 项/0 分 vs 加固配置 0 项/100 分）。

## V3 评审修复与复验记录

独立评审 Reviewer-B 核验通过（PASS）：10 项规则覆盖 Kafka/RPC/Admin/SR 全平面，--self-test 100% 通过。

## 权威参照

- [Redpanda Documentation: Security & TLS Configuration](https://docs.redpanda.com/current/manage/security/)
- [Redpanda Documentation: Broker Configuration Properties (redpanda.yaml)](https://docs.redpanda.com/current/reference/node-properties/)
- [MITRE CWE-319: Cleartext Transmission of Sensitive Information](https://cwe.mitre.org/data/definitions/319.html)
