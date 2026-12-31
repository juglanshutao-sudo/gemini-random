# Infisical Docker Compose & .env Offline Security Auditor (CVE-2026-158560 / GHSA-mqcr-52qj-hhv9)

**Batch**: `20261231-g31u` | **Slot**: `P07` | **Category**: `C` | **Stage**: `V3`

## Overview
Offline static security auditor for Infisical self-hosted deployments covering CVE-2026-158560 (<= v0.161.0 `oauth2Login` improper authentication, fixed in 0.161.1), strict hex ENCRYPTION_KEY & AUTH_SECRET validation, plaintext SITE_URL, and container hardening.

## Core Mechanism
Static Compose/.env auditor enforcing strict 32/64-char hex `ENCRYPTION_KEY` format + Shannon entropy, digest-pin awareness, IPv6 loopback range handling, and SARIF 2.1.0 CI gating.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-mqcr-52qj-hhv9
- https://github.com/infisical/infisical
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Generic secret linters do not validate Infisical's 16/32-byte hex `ENCRYPTION_KEY` requirement or `oauth2Login` version thresholds; this dedicated offline auditor prevents misconfigured secret-manager deployments.

## Verified V2 Results & Testing
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P07` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Security Red-Team reviewer (R4)): Added strict hex (`^[0-9a-fA-F]{32|64}$`) + Shannon entropy validation on `ENCRYPTION_KEY`; fixed `@sha256:` digest-only false positive and `[::1]:8080-8081:8080-8081` IPv6 port-range false positive; added inline-comment stripping and `privileged`/`cap_add` checks.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/auditor.py`
