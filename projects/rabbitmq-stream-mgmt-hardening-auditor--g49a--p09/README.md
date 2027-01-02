# RabbitMQ Stream Management Hardening Auditor (CVE-2026-67218)

- **Batch / Slot**: `20270101-g49a` / `P09`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency offline security auditor for `rabbitmq.conf` and `enabled_plugins` detecting CVE-2026-67218 (Sep 24 2026, RabbitMQ < 4.0.22 / < 4.1.11 / < 4.2.6 `rabbitmq_stream_management` view-only privilege escalation), default guest/weak credentials, and wildcard listeners, emitting JSON and SARIF 2.1.0.

## Public Real-Demand Evidence (2026 CVE)
- https://www.sentinelone.com/vulnerability-database/cve-2026-67218/

## Reference Projects & Gap Analysis
- [rabbitmq-diagnostics](https://www.rabbitmq.com/docs/cli) — **Gap**: Requires a live running RabbitMQ broker rather than offline `rabbitmq.conf` + `enabled_plugins` CVE-2026-67218 auditing.
- [Checkov / Trivy](https://github.com/aquasecurity/trivy) — **Gap**: Lacks Erlang-term `enabled_plugins` comment-aware parsing and RabbitMQ 4.0/4.1/4.2 branch-specific CVE-2026-67218 rules.
- [RabbitMQ Cluster Operator](https://github.com/rabbitmq/cluster-operator) — **Gap**: Deploys RabbitMQ clusters on Kubernetes without offline SARIF 2.1.0 configuration posture auditing.

## V2 Verified Highlights & Remediation
- Detects CVE-2026-67218 (RabbitMQ < 4.0.22, < 4.1.11, < 4.2.6 including prereleases) when `rabbitmq_stream_management` is actively enabled.
- R4 V2 hardening: honors active `rabbitmq_version` key, strips Erlang `%` comments in `enabled_plugins` (eliminating false positives on commented plugins), catches IPv6 `::0` wildcards, unquotes `default_pass` before length checks, and enforces last-write-wins.
- Emits JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/auditor.py samples/insecure_rabbitmq.conf --format sarif
```

## Review & Verification
- **Adversarial Review**: R4 (Security Auditors QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
