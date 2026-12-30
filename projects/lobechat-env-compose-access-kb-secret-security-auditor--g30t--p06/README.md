# LobeChat Offline Compose/.env Security & CVE-2026-59098 Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g30t` / `P06`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/cli.py`

## Overview

Offline static security auditor for LobeChat Docker Compose and .env deployments detecting CVE-2026-59098 (<= 2.2.9 KB chunk access control bypass), weak comma-separated ACCESS_CODE / KEY_VAULTS_SECRET, and network exposure with SARIF 2.1.0 output.

## Core Mechanism

Compose-over-.env precedence resolution, per-token validation of comma-separated ACCESS_CODE values, semver/digest CVE matching, exact loopback port audit, and SARIF 2.1.0 CI reporting.

## Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-w676-mrp6-5fqq
- https://github.com/lobehub/lobehub
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Standard container scanners flag OS packages rather than LobeChat-specific app env pitfalls such as weak entries inside comma-separated `ACCESS_CODE` lists or vulnerable `<= 2.2.9` KB chunk endpoints. This offline auditor checks both CVE-2026-59098 and LobeChat auth config pre-deployment.

## Key Verified Results

- Verifies **CVE-2026-59098** (`GHSA-w676-mrp6-5fqq`, LobeChat `<= 2.2.9`), comma-separated `ACCESS_CODE`, `KEY_VAULTS_SECRET`, `user: root`, and port exposure.
- **4/4 unit & red-team bypass tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P06` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent security red-team reviewer (R4)) followed by targeted fixes: Added per-token comma-separated `ACCESS_CODE` strength audit, fixed `@sha256:`/registry-port/pre-release semver parsing, exact loopback & `network_mode: host` checks, `user: root` audit, Compose-over-.env precedence, SARIF 2.1.0 rules metadata, and missing-file non-zero exit.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
