# Actual Budget Docker Compose & .env Offline Security Auditor (CVE-2026-33318 / GHSA-prp4-2f49-fcgp)

**Batch**: `20261231-g31u` | **Slot**: `P09` | **Category**: `C` | **Stage**: `V3`

## Overview
Offline static security auditor for Actual Budget self-hosted servers covering CVE-2026-33318 (< 26.4.0 OpenID privilege escalation via `/account/change-password`), omitted/password-inclusive `ACTUAL_ALLOWED_LOGIN_METHODS`, wildcard IPv4/IPv6 `ACTUAL_TRUSTED_PROXIES`, and plaintext public binds.

## Core Mechanism
Default-aware OpenID fallback auditor, comma-separated IPv4/IPv6 wildcard proxy parser (`*`, `0.0.0.0/0`, `::/0`), default/IPv6 public bind TLS check, and SARIF 2.1.0 output.

## Reference Projects & Gap Analysis
- https://github.com/advisories/ghsa-prp4-2f49-fcgp
- https://github.com/actualbudget/actual
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: OpenID-migrated Actual Budget deployments frequently omit `ACTUAL_ALLOWED_LOGIN_METHODS` (silently keeping password fallback open to CVE-2026-33318) or expose wildcard IPv6 trusted proxies; this offline auditor catches both in CI.

## Verified V2 Results & Testing
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P09` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Security Red-Team reviewer (R4)): Fixed `AUTH-001` to flag omitted or empty `ACTUAL_ALLOWED_LOGIN_METHODS` when `ACTUAL_LOGIN_METHOD=openid`; fixed `NET-003` to inspect comma-separated proxy lists and `::/0`; fixed `TLS-001` to catch `ACTUAL_HOSTNAME=::` or unset default public bind; updated hardened example.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/auditor.py`
