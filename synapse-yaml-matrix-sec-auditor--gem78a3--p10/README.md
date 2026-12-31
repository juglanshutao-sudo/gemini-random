# Matrix Synapse homeserver.yaml 自托管通信安全配置审计器

- **项目编号**：`synapse-yaml-matrix-sec-auditor--gem78a3--p10`
- **所属批次**：`20270101-gem-78a3`（P10）
- **类别**：C · 自托管与DevSecOps配置安全审计
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

离线审计 Matrix Synapse `homeserver.yaml` 的 Python 安全审计器（SY-01~SY-07），覆盖开放注册防护、三类核心密钥全量独立审计、HTTPS public_baseurl、明文监听绑定、PostgreSQL 强口令与 SQLite 生产禁用、联邦 TLS 校验及 URL 预览双段 SSRF 黑名单。

## 真实需求证据

Matrix Synapse 自托管即时通信节点在生产环境中常见开放无令牌注册、弱或缺失密钥（registration_shared_secret / macaroon_secret_key / form_secret）、0.0.0.0 明文监听、SQLite 误用于生产或 url_preview 缺少回环/元数据段黑名单导致 SSRF。

## V3 评审修复与复验记录

响应独立评审意见：(1) 捕获 `yaml.YAMLError`；(2) 对 `registration_shared_secret`、`macaroon_secret_key`、`form_secret` 全量检查缺失或弱口令（无提前 break）；(3) SY-01 严格校验 `is True`；(4) SY-05 纳入 `sqlite3` 生产告警；(5) SY-07 强制要求同时封禁 `127.0.0.0/8` 与 `169.254.0.0/16`。复验 PASS（insecure=7, score=0; hardened=0, score=100）。

## 权威参照

- [Matrix Synapse Configuration Manual](https://element-hq.github.io/synapse/latest/usage/configuration/config_documentation.html)
- [Matrix Synapse GitHub Repository](https://github.com/element-hq/synapse)
- [CIS / OWASP Self-Hosted Messaging Hardening Guidelines](https://cheatsheetseries.owasp.org/)
