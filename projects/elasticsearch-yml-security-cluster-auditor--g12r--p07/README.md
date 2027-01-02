# Elasticsearch & OpenSearch elasticsearch.yml Security & Cluster Auditor CLI

- **批次 / 槽位**: `20261230-g12r` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/es_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Elasticsearch & OpenSearch elasticsearch.yml security auditor checking xpack.security.* and OpenSearch plugins.security.* TLS/auth enforcement, verification_mode: none, list-valued network.host exposure, wildcard/regex CORS with allow-credentials, and destructive wildcard deletes.

## 核心机制

Dual Elasticsearch (xpack.security.*) and OpenSearch (plugins.security.*) key detection eliminating OpenSearch false positives, list-normalized network.host/network.bind_host exposure checks (0.0.0.0, ::, _site_, _global_, _all_), TLS verification_mode: none flagging, and CORS allow-credentials CRITICAL escalation.

## V2–V3 实测结果与验收结论

All V2 Elasticsearch/OpenSearch auditor tests PASS including zero false positives on hardened OpenSearch plugins.security.* configs, list-valued network.host=['127.0.0.1','0.0.0.0'], verification_mode: none, and CRITICAL CORS wildcard + allow-credentials.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER OpenSearch plugins.security.* false positives and list-valued network.host/network.bind_host bypasses.
- Added ELS008 verification_mode: none check and expanded ELS004 to handle regex/list CORS origins with CRITICAL escalation when allow-credentials: true.

## 真实需求证据

- https://github.com/elastic/elasticsearch/issues/112893
- https://github.com/elastic/elasticsearch/issues/107040
- https://github.com/elastic/elasticsearch/issues/96874
- https://github.com/opensearch-project/security/issues/4780
- https://github.com/opensearch-project/security/issues/4739

## 参考项目与文献

- https://www.elastic.co/guide/en/elasticsearch/reference/8.19/security-basic-setup.html
- https://www.elastic.co/guide/en/elasticsearch/reference/8.19/bootstrap-checks-xpack.html
- https://docs.opensearch.org/latest/security/configuration/tls/
- https://github.com/opensearch-project/security
