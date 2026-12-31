# Memos Docker Compose & .env Offline Security Auditor (CVE-2026-6634 / GHSA-gqp3-hfc3-8q54)

**Batch**: `20261231-g31u` | **Slot**: `P08` | **Category**: `C` | **Stage**: `V3`

## Overview
Offline static security auditor for Memos self-hosted deployments covering CVE-2026-6634 (<= v0.22.1 `UpdateInstanceSetting` improper authorization), `MEMOS_MODE` dev/demo exposure, public workspace flags, URL-decoded `MEMOS_DSN` TLS downgrade (`disable/allow/prefer`), and container hardening.

## Core Mechanism
URL-decoding + query-parameter DSN analyzer (`sslmode=disable/allow/prefer`), truthy boolean parsing, inline-comment stripping, and SARIF 2.1.0 CI exit-code gating.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-gqp3-hfc3-8q54
- https://github.com/usememos/memos
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Standard Compose linters miss Memos-specific `MEMOS_MODE=demo`, URL-encoded `MEMOS_DSN` `sslmode` downgrades, and CVE-2026-6634 version thresholds; this auditor flags all of them offline before deployment.

## Verified V2 Results & Testing
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P08` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Security Red-Team reviewer (R4)): Added `unquote()` + `parse_qs()` on `MEMOS_DSN` catching URL-encoded `sslmode%3Ddisable`, `allow`, and `prefer`; normalized `MEMOS_PUBLIC=1/yes/true`; stripped inline `#` comments on `MEMOS_MODE` and `network_mode: host`; added `privileged`/`cap_add` checks.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/auditor.py`
