# OpenClaw Docker Execution & PATH Command Injection Offline Security Auditor (CVE-2026-24763)

- **Batch / Slot**: `20261231-g33w` / `P06`
- **Category**: `C` (Real-Demand Security Auditor)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Offline Compose/env security auditor for OpenClaw deployments detecting CVE-2026-24763 (< v2026.1.29), writable container runtime sockets, escape capabilities, and weak gateway tokens with SARIF 2.1.0 output.

## Verified Results & Verification Notes

Offline CLI verified on vulnerable/hardened fixtures plus R4 red-team suite (long-syntax `read_only: false` `/run/docker.sock`, `SYS_ADMIN`, `v2026.1.29-rc1`, empty `*_FILE`).

## Reference Projects & Gap Analysis

- [GHSA-mc68-q9jw-2h3v Advisory](https://github.com/advisories/GHSA-mc68-q9jw-2h3v) — Official advisory for authenticated Docker PATH command injection; no built-in Compose pre-deploy scanner.
- [NVD CVE-2026-24763](https://nvd.nist.gov/vuln/detail/CVE-2026-24763) — CVE specification without static detection of long-syntax socket mounts or `cap_add: SYS_ADMIN` escape equivalents.
- [OpenClaw v2026.1.29 Release](https://github.com/openclaw/openclaw/releases/tag/v2026.1.29) — Upstream fix release; lacks offline CI gating against prerelease tags or `DOCKER_HOST=tcp://` exposure.

## V2 Adversarial Review Remediations

Reviewed by: R4 (Security Red-Team).

- Added structural short- and long-syntax volume parser covering `/var/run/docker.sock`, `/run/docker.sock`, `/run/podman/podman.sock`, and `DOCKER_HOST=tcp://` exposure.
- Expanded `OCLAW-002` to detect escape equivalents (`privileged: 'true'`, `cap_add: SYS_ADMIN/ALL`, `pid: host`, `security_opt: unconfined`) and rejected empty `OPENCLAW_GATEWAY_TOKEN_FILE: ''`.
- Added prerelease-aware CalVer (`v2026.1.29-rc1 < v2026.1.29`) and per-entry YAML line numbers.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
