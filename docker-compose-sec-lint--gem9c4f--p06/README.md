# P06 — Offline docker-compose.yml Security & Production Readiness Linter CLI

- **Project ID**: `docker-compose-sec-lint--gem9c4f--p06`
- **Batch**: `20261230-gem-9c4f` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `compose_lint.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Platform engineers need fast pre-commit/CI checks for docker-compose.yml to block privileged containers, host namespaces, runtime socket mounts, unpinned :latest images, root UIDs, and hardcoded secrets before deployment.

## Overview
Offline static security linter for docker-compose.yml auditing privileged mode, host namespaces (network/pid/ipc/uts/cgroup/userns), container runtime sockets, registry-port-aware image pinning, root UID, hardcoded secrets, healthchecks, and memory limits.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer B flagged registry-port image bypass (registry:5000/app:latest), secret regex false positives on password_file/token_ttl and missed $-prefixed literals, quoted privileged:'true', extra namespaces/sockets, and YAML comment stripping.
- **V3 (Fixes & Regression)**: Implemented last-segment tag parser, safe-key suffix allowlist + $-prefix secret detection, quoted privileged & extra host namespace/socket rules, and YAML whitespace-preceded comment rule; self-test 2/2 PASS.

## Authoritative References
- [CIS Docker Benchmark — Container Runtime Security Controls](https://www.cisecurity.org/benchmark/docker)
- [Compose Specification (compose-spec.io)](https://compose-spec.io/)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
