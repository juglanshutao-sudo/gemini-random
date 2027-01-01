# Quickwit (quickwit.yaml) 云原生分布式搜索引擎安全审计器

- **项目编号**：`quickwit-yaml-search-sec-auditor--gem103a9--p10`
- **所属批次**：`20270102-gem-103a9`（槽位 `P10`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`quickwit_auditor.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1
- **真实需求证据**：是（对应真实工程运维/安全审计痛点）

## 项目简介

面向云原生日志/全文搜索引擎 Quickwit 的离线 quickwit.yaml 安全审计器，覆盖通配监听无 REST TLS、通配 CORS、PostgreSQL metastore 明文凭据与 sslmode=disable、硬编码 S3 密钥、明文 HTTP 对象存储端点、临时 /tmp 索引目录、公网暴露未鉴权 Jaeger 摄入与默认 cluster_id（QW-000~009），真实需求对应云原生检索集群凭据泄露与未授权暴露治理。

## V3 评审修复与复验

依据独立评审（Reviewer-B，MINOR）强化四项边界判定：listen_address 剥离端口后再判通配（捕获 0.0.0.0:7280）、要求 rest.tls 同时配置非空 cert_path 与 key_path、CORS 通配符去除首尾空白、以及精确匹配 /tmp 目录避免 /tmp_backup 误报，全部测试通过。

## 权威参照（≥3）

- [Quickwit Official Documentation — Node Configuration (quickwit.yaml)](https://quickwit.io/docs/configuration/node-config)
- [Quickwit Official Documentation — TLS & Security](https://quickwit.io/docs/configuration/node-config#rest-configuration)
- [CIS Benchmarks — Cloud Native & Storage Security Principles](https://www.cisecurity.org/cis-benchmarks)
