# Karakeep Docker Compose & .env Offline Security Auditor (CVE-2026-75774 / GHSA-g3wj-5278-jq3m)

**Batch**: `20261231-g31u` | **Slot**: `P06` | **Category**: `C` | **Stage**: `V3`

## Overview
Offline static security auditor for Karakeep self-hosted deployments covering CVE-2026-75774 (<= v0.32.0 OAuth Sign-In improper authentication), NEXTAUTH_SECRET entropy, open signups, dangerous OAuth email account linking, and crawler internal-hostname SSRF exposure.

## Core Mechanism
Hardened Compose/.env static analyzer with SARIF 2.1.0 reporting, truthy-boolean normalization (`true/1/yes`), independent `CRAWLER_ALLOWED_INTERNAL_HOSTNAMES` SSRF detection, and container privilege checks.

## Reference Projects & Gap Analysis
- https://github.com/advisories/ghsa-g3wj-5278-jq3m
- https://github.com/karakeep-app/karakeep
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Live scanners cannot inspect private `.env` OAuth linking flags or crawler SSRF allowlists before rollout; this offline CI auditor enforces patched Karakeep versions and hardened auth/crawler settings pre-deploy.

## Verified V2 Results & Testing
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P06` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Security Red-Team reviewer (R4)): Decoupled `SSRF-001` (`CRAWLER_ALLOWED_INTERNAL_HOSTNAMES`) from adblocker flag; normalized truthy values (`1`/`yes`/`true`) with inline-comment stripping; added repeating-pattern/Shannon entropy secret check, `nightly`/`dev` floating tag detection, and long-syntax port/volume parsing.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/auditor.py`
