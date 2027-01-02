# Grafana Loki loki.yaml 多租户认证、保留期、路径遍历与 Ring 安全审计器

- **槽位 / 批次**: `P06` / `20261230-g18x`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Grafana Loki YAML 配置文件，检测 auth_enabled: false 多租户隔离关闭、缺少 limits_config.reject_old_samples 与 retention_period、无 TLS 的 HTTP/gRPC 监听端口、路径遍历风险目录以及硬编码存储凭据，支持 SARIF 2.1.0。

## 核心机制

采用安全 YAML 解析与结构化键路径校验，对布尔值、空字段与通配监听地址做语义判定，覆盖 CVE-2026-42129 与多租户鉴权缺失问题。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准检出 auth_enabled 关闭、缺少 reject_old_samples / retention_period、存储路径穿越与明文监听。

## V2 独立对抗评审整改摘要

- 加强 YAML 非标准布尔值与嵌套 limits_config/server/storage_config 边界检查。
- 补齐路径遍历与硬编码 S3/GCS 凭据拦截规则，加固配置零误报。

## 公开可核验需求证据

- https://grafana.com/security/security-advisories/cve-2026-42129/
- https://github.com/grafana/loki/issues/26464
- https://github.com/grafana/loki/issues/21122
- https://github.com/grafana/loki/issues/19197

## 参考项目与文献

- https://grafana.com/docs/loki/latest/configure/
- https://grafana.com/docs/loki/latest/operations/authentication/
- https://grafana.com/docs/loki/latest/operations/multi-tenancy/
