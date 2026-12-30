# Grafana Loki loki.yaml 日志集群安全审计器

- **项目编号**: `loki-yaml-log-sec-auditor--gem36e3--p07`（批次 `20261231-gem-36e3` / 槽位 `P07`）
- **分类**: C — 真实运维安全审计与协议调试工具
- **入口文件**: `audit_loki.py`
- **独立评审数**: 1

## 概述

审计 Loki 多租户 auth_enabled、非空 TLS 证书配置、S3 insecure=true、硬编码对象存储凭证、分析遥测与旧样本拒收策略。

## V3 修订与复验

V2 独立评审发现重复键只检首项、空 http_tls_config 绕过与 analytics 抑制 bug；V3 已全面修复并通过对抗回归测试。

## 权威参照

- [Grafana Loki Docs — Configuration Reference](https://grafana.com/docs/loki/latest/configure/)
- [Grafana Loki Docs — Multi-tenancy](https://grafana.com/docs/loki/latest/operations/multi-tenancy/)
- [CWE-798 — Hard-coded Credentials](https://cwe.mitre.org/data/definitions/798.html)
