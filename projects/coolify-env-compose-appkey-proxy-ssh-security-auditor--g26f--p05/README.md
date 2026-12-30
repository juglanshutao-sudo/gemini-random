# Coolify Offline .env & Docker Compose Security Auditor (SARIF 2.1.0)

**Batch**: `20261231-g26f` | **Slot**: `P05` | **Domain**: `C` | **Category**: `real_demand` | **Status**: `V3`

## Overview
Offline static security auditor for self-hosted Coolify deployments checking APP_KEY entropy, APP_DEBUG, container escape primitives, Docker socket mounts, proxy-bypass DB ports, and vulnerable image tags (< 4.0.0-beta.471).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R4 (Security Red-Team)

- Added Compose env_file loading (string, list, and dict forms), bracketed IPv6 port parsing ([::1] vs [::]), and registry-port-safe tag extraction.
- Hardened container-escape rules to catch string privileged: 'true', network_mode: host, pid: host, cap_add: SYS_ADMIN/ALL, and docker.sock even with :ro.
- Enforced 43+ char base64 APP_KEY length using removeprefix('base64:') and expanded red-team unit tests.

## Verified References
- [NVD — CVE-2025-22605 (Coolify SSH Command Injection)](https://nvd.nist.gov/vuln/detail/CVE-2025-22605)
- [NVD — CVE-2026-34594 (Coolify Destination Network Command Injection)](https://nvd.nist.gov/vuln/detail/CVE-2026-34594)
- [NVD — CVE-2026-59734 (Coolify ApplicationDeploymentJob Command Injection)](https://nvd.nist.gov/vuln/detail/CVE-2026-59734)
- [Coolify Docs — Security Model](https://coolify.io/docs/core/security-model)
- [Coolify Docs — Networking in Coolify](https://coolify.io/docs/core/networking-in-coolify)
