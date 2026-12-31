# Docmost Docker Compose & .env Offline Security Auditor (CVE-2026-33193 / GHSL-2026-052)

**Batch**: `20261231-g31u` | **Slot**: `P05` | **Category**: `C` | **Stage**: `V3`

## Overview
Offline static auditor for Docmost self-hosted Docker Compose/.env deployments targeting CVE-2026-33193 (<= v0.25.3 stored XSS via MIME-type spoofing), APP_SECRET entropy, plaintext APP_URL, upload-limit DoS, and container/network hardening with SARIF 2.1.0 output.

## Core Mechanism
Zero-dependency Compose/.env parser with inline-comment stripping, `${VAR}` expansion, long-syntax ports/volumes, Shannon entropy secret auditing, unit-aware `FILE_UPLOAD_SIZE_LIMIT` parsing, and CI `--fail-on` exit codes.

## Reference Projects & Gap Analysis
- https://securitylab.github.com/advisories/GHSL-2026-052_docmost/
- https://github.com/docmost/docmost
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Nuclei templates require live network probing against a running Docmost instance, whereas this auditor catches CVE-2026-33193 version pinning, weak APP_SECRET entropy, upload-limit abuse, and container-escape flags offline in CI before deployment.

## Verified V2 Results & Testing
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P05` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Security Red-Team reviewer (R4)): Blocked all R4 bypasses: inline `#` comment stripping, `${VAR}` image expansion, digest-only pin support, flow/long-syntax ports & volumes, `privileged: true` (CTR-003) & `cap_add` (CTR-004), Shannon entropy secret check, and numeric `kb/mb/gb/tb` upload-limit parsing decoupled from telemetry.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/auditor.py`
