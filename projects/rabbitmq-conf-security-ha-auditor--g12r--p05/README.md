# RabbitMQ rabbitmq.conf Security & HA Auditor CLI

- **批次 / 槽位**: `20261230-g12r` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/rabbitmq_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline RabbitMQ rabbitmq.conf security & HA auditor catching multi-listener plaintext AMQP exposure, missing TLS cert/key/CA files, weak TLS 1.0/1.1 versions, remote loopback_users exposure, dual HTTP+HTTPS management listeners, NaN memory watermarks, and split-brain partition_handling.

## 核心机制

Quote-aware '#' comment stripping without requiring leading whitespace, full listeners.tcp.* / listeners.ssl.* enumeration, required ssl_options.{certfile,keyfile,cacertfile} checks, math.isfinite watermark guard, $(env:...) secret-substitution allowlist, and cluster_partition_handling=ignore HA check.

## V2–V3 实测结果与验收结论

All V2 RabbitMQ auditor adversarial tests PASS including listeners.tcp.1 multi-listener bypass, missing certfile/keyfile/cacertfile, no-space inline # comments, dual management HTTP+HTTPS, NaN watermark guard, $(env:...) placeholder allowlist, and cluster_partition_handling=ignore.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER multi-listener plaintext bypass (listeners.tcp.1) and listeners.ssl.default=none false suppression, and added RMQ009 required TLS certfile/keyfile/cacertfile checks.
- Fixed quote-aware inline '#' stripping without leading whitespace, dual management.tcp.port+ssl.port detection, loopback_users.<user>=false coverage, math.isfinite watermark guard, and RMQ010 cluster_partition_handling=ignore.

## 真实需求证据

- https://github.com/rabbitmq/rabbitmq-server/issues/16499
- https://github.com/rabbitmq/rabbitmq-server/issues/14974
- https://github.com/rabbitmq/rabbitmq-server/issues/14202
- https://github.com/rabbitmq/rabbitmq-server/issues/12464
- https://github.com/rabbitmq/rabbitmq-server/issues/10281

## 参考项目与文献

- https://www.rabbitmq.com/docs/production-checklist
- https://www.rabbitmq.com/docs/ssl
- https://www.rabbitmq.com/docs/access-control
- https://www.rabbitmq.com/docs/quorum-queues
- https://github.com/rabbitmq/rabbitmq-server/blob/main/deps/rabbit/docs/rabbitmq.conf.example
