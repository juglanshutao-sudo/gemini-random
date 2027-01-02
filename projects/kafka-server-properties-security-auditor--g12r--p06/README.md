# Apache Kafka server.properties Security & ACL Auditor CLI

- **批次 / 槽位**: `20261230-g12r` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/kafka_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Apache Kafka server.properties security auditor detecting PLAINTEXT/SASL_PLAINTEXT listeners and advertised.listeners, unencrypted inter-broker replication, missing authorizers, allow.everyone.if.no.acl.found=true, missing mTLS, disabled SSL hostname verification, and unclean leader election.

## 核心机制

Spec-compliant Java .properties parser supporting unescaped '=' or ':' delimiters, backslash line continuations, and escapes; full listener.security.protocol.map resolution across listeners, advertised.listeners, and inter.broker.listener.name; plus KFK008 empty ssl.endpoint.identification.algorithm check.

## V2–V3 实测结果与验收结论

All V2 Kafka auditor adversarial tests PASS including ':' delimiter parsing, custom listener mapped to SASL_PLAINTEXT, advertised.listeners PLAINTEXT exposure, inter-broker replication protocol check, and empty ssl.endpoint.identification.algorithm.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER Java .properties parser to support ':' delimiters, line continuations, and escapes, and resolved listener.security.protocol.map for both PLAINTEXT and SASL_PLAINTEXT across listeners and advertised.listeners.
- Added KFK008 empty ssl.endpoint.identification.algorithm hostname-verification check and KFK009 inter-broker protocol encryption check.

## 真实需求证据

- https://github.com/strimzi/strimzi-kafka-operator/issues/13166
- https://github.com/strimzi/strimzi-kafka-operator/issues/12364
- https://github.com/strimzi/strimzi-kafka-operator/issues/11854
- https://github.com/strimzi/strimzi-kafka-operator/issues/11612
- https://github.com/strimzi/strimzi-kafka-operator/issues/10153

## 参考项目与文献

- https://kafka.apache.org/44/security/security-model/
- https://kafka.apache.org/28/security/encryption-and-authentication-using-ssl/
- https://github.com/conduktor/kafka-security-scanner
- https://github.com/Netcracker/qubership-kafka-security
