# Eclipse Mosquitto mosquitto.conf Security Auditor CLI

- **批次 / 槽位**: `20261230-g11q` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/mosquitto_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline Eclipse Mosquitto mosquitto.conf security auditor detecting anonymous MQTT access, non-loopback plaintext listeners, deprecated TLS 1.0/1.1, missing password/mTLS/ACL auth, unlimited connection/queue settings, and websockets max_connections caveats.

## 核心机制

Inline # comment stripping, legacy global bind_address default-listener synthesis, mTLS (require_certificate + cafile/capath) and per-listener auth_plugin recognition, websockets max_connections advisory (MQT008), and max_queued_bytes 0 OOM detection.

## V2–V3 实测结果与验收结论

All V2 Mosquitto auditor tests PASS including inline # comment stripping, legacy global bind_address synthesis, mTLS & auth_plugin recognition, max_queued_bytes 0, and websockets MQT008 advisory.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER inline # comment stripping and legacy global bind_address handling (synthesizing default listener 1883 instead of returning early).
- Accepted mTLS and per-listener auth_plugin for MQT004/MQT005, added MQT008 websockets max_connections advisory, and flagged max_queued_bytes 0.

## 真实需求证据

- https://github.com/eclipse-mosquitto/mosquitto/issues/3850
- https://github.com/eclipse-mosquitto/mosquitto/issues/3475
- https://github.com/eclipse-mosquitto/mosquitto/issues/3455
- https://github.com/eclipse-mosquitto/mosquitto/issues/3330

## 参考项目与文献

- https://mosquitto.org/man/mosquitto-conf-5.html
- https://mosquitto.org/documentation/authentication-methods/
- https://mosquitto.org/man/mosquitto-tls-7.html
- https://github.com/owlsecx/OMqttX
