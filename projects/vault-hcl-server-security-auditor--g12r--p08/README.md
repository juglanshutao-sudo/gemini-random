# HashiCorp Vault & OpenBao server.hcl Security Auditor CLI

- **批次 / 槽位**: `20261230-g12r` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/vault_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline HashiCorp Vault / OpenBao server.hcl and JSON config security auditor auditing every listener and storage block independently for tls_disable, weak tls_min_version, missing tls_cert_file/tls_key_file, disable_mlock, raw_storage_endpoint, non-HA storage, public UI, and wildcard cluster_address.

## 核心机制

Dual HCL + JSON (.hcl.json) configuration parser, single-pass quote-aware /*...*/ + // + # comment stripper, brace-counted multi-listener & multi-storage block extraction, per-listener TLS cert/key enforcement, and VLT007/VLT008 UI & cluster_address exposure checks.

## V2–V3 实测结果与验收结论

All V2 Vault/OpenBao auditor tests PASS including multi-listener independent auditing (catching weak TLS/missing cert on 2nd listener), full JSON config support, quote-safe comment stripping, and ui=true / cluster_address checks.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER Vault JSON config bypass (.hcl.json) and multi-listener/multi-storage global regex bypass via brace-depth block extraction.
- Fixed quote-aware single-pass /*...*/ comment stripping, per-listener tls_cert_file + tls_key_file checks, and added VLT007/VLT008 UI & cluster_address rules.

## 真实需求证据

- https://github.com/hashicorp/vault/issues/32084
- https://github.com/hashicorp/vault/issues/31634
- https://github.com/hashicorp/vault/issues/29368
- https://github.com/openbao/openbao/issues/4645
- https://github.com/openbao/openbao/issues/2319

## 参考项目与文献

- https://developer.hashicorp.com/vault/docs/concepts/production-hardening
- https://openbao.org/docs/configuration/
- https://openbao.org/docs/configuration/listener/tcp/
- https://openbao.org/docs/platform/k8s/helm/run/
