# MongoDB mongod.conf Security & TLS Auditor CLI

- **批次 / 槽位**: `20261230-g11q` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/mongod_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline MongoDB mongod.conf YAML security auditor checking RBAC authorization, IPv4/IPv6 public exposure without requireTLS, preferTLS/allowTLS downgrade risks, weak TLS protocols, certificate validation bypasses, server-side JS, replica-set auth, and audit logging.

## 核心机制

IPv6 bracket stripping on bindIp (catching '127.0.0.1,[::]'), _as_bool coercion for bindIpAll/allowInvalidCertificates/javascriptEnabled, legacy net.ssl.mode: requireSSL deprecation handling (MNG009), preferTLS/preferSSL downgrade flagging (MNG003), and MNG008 disabledProtocols TLS1_0/TLS1_1 check.

## V2–V3 实测结果与验收结论

All V2 MongoDB auditor tests PASS including bracketed IPv6 [::] exposure, string boolean coercion, preferTLS downgrade detection, legacy requireSSL deprecation notice, and MNG008 disabledProtocols check.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER IPv6 bracketed bindIp parsing ('127.0.0.1,[::]') and string boolean coercion for bindIpAll/allowInvalidCertificates/javascriptEnabled.
- Added MNG008 disabledProtocols TLS1_0/TLS1_1 check, flagged preferTLS/preferSSL under MNG003, and emitted MNG009 deprecation notice for legacy net.ssl.mode: requireSSL.

## 真实需求证据

- https://github.com/docker-library/mongo/issues/758
- https://github.com/docker-library/mongo/issues/739
- https://github.com/bitnami/containers/issues/50109
- https://github.com/bitnami/containers/issues/39465
- https://github.com/bitnami/containers/issues/32663

## 参考项目与文献

- https://www.mongodb.com/docs/manual/administration/security-checklist/
- https://www.mongodb.com/docs/manual/core/tls/configure-server-tls-tutorial/
- https://www.mongodb.com/docs/manual/tutorial/configure-ssl/
