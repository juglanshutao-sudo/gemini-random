# Envoy Proxy Listener, Admin & RBAC Security Auditor CLI

- **批次 / 槽位**: `20261230-g10p` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/envoy_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Envoy bootstrap YAML security auditor detecting exposed admin interfaces, plaintext raw_buffer TLS bypasses, permissive default_filter_chain configs, wildcard RBAC principals, and missing mTLS validation contexts.

## 核心机制

Unix admin.address.pipe allowance, ipaddress.is_unspecified IPv6 exposure checks, raw_buffer TLS bypass rejection, default_filter_chain auditing, recursive RBAC or_ids/source_ip inspection, and combined_validation_context support.

## V2–V3 实测结果与验收结论

All V2 Envoy proxy security audit tests pass including IPv6 unspecified addresses, Unix admin pipes, raw_buffer TLS bypass, default_filter_chain, and recursive RBAC rules.

## V2 独立对抗评审整改摘要

- Added yaml.YAMLError handling, accepted Unix admin.address.pipe, and used ipaddress.is_unspecified for IPv4/IPv6 admin checks.
- Blocked raw_buffer TLS bypasses, audited default_filter_chain, and added recursive RBAC or_ids/source_ip + combined_validation_context checks.

## 真实需求证据

- https://github.com/envoyproxy/envoy/issues/37140
- https://github.com/envoyproxy/envoy/issues/35421
- https://github.com/envoyproxy/envoy/issues/34241
- https://github.com/envoyproxy/envoy/issues/29769

## 参考项目与文献

- https://www.envoyproxy.io/docs/envoy/v1.35.11/operations/admin
- https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers
- https://www.envoyproxy.io/docs/envoy/latest/start/sandboxes/rbac
- https://github.com/suzuki-shunsuke/github-action-validate-envoy-proxy
