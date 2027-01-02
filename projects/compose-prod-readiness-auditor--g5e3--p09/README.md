# Docker Compose Production-Readiness Auditor CLI

- **Batch / Slot**: `20261230-g5e3` / `P09`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/compose_auditor.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Offline docker-compose.yml production-readiness auditor checking exposed host ports (short/long syntax + IPv6 [::]), hardcoded or ${VAR:-default} fallback secrets, mutable image tags with registry ports, disabled healthchecks, and dangerous Linux capabilities.

## Core Mechanism

Long-syntax ports/volumes parser, IPv6 [::] binding detection, ${VAR:-default} fallback secret inspection, KEY: null pass-through allowance, registry-port-aware tag parsing (localhost:5000/myapp), and cap_add/pid:host/ipc:host rules.

## Verified Results & Findings

Audits Compose stacks for production hazards across networking, secrets hygiene, supply-chain pinning, restart/healthcheck resilience, and container privilege escalation.

## V2 Adversarial Review Remediation

- Added long-syntax ports/volumes support and IPv6 [::] public-bind detection.
- Distinguished KEY: null environment pass-through from hardcoded ${VAR:-default} fallback secrets.
- Fixed image tag parser for registry ports (localhost:5000/myapp), handled healthcheck: {disable: true}, and added cap_add/pid:host/ipc:host checks.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified Real-Demand Evidence (2023–2026)

- https://github.com/docker/compose/issues/10155
- https://github.com/aquasecurity/trivy/issues/8729
- https://github.com/docker/compose/issues/13215

## Verified References

- https://github.com/docker/compose
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov
- https://github.com/hadolint/hadolint
