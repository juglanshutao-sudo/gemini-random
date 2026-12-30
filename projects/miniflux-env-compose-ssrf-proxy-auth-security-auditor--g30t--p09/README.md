# Miniflux Offline Compose/.env Security & CVE-2026-21885 SSRF Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g30t` / `P09`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/cli.py`

## Overview

Offline static security auditor for Miniflux Docker Compose and .env deployments detecting CVE-2026-21885 (<= 2.2.15 /proxy SSRF), `MEDIA_PROXY_MODE` risk, URL hostname spoofing (`http://evil.com/?localhost`), weak admin credentials, and public exposure.

## Core Mechanism

`urllib.parse.urlparse` hostname validation (defeating query-string localhost spoofing), semver/digest CVE-2026-21885 matching, Compose-over-.env precedence, exact loopback port audit, and SARIF 2.1.0 output.

## Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-xwh2-742g-w3wp
- https://github.com/miniflux/v2
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Miniflux's media proxy settings (`MEDIA_PROXY_MODE`, `MEDIA_PROXY_CUSTOM_URL`, `BASE_URL`) directly govern SSRF blast radius. This offline auditor checks CVE-2026-21885 and hostname-parsed URL hygiene before containers ever start.

## Key Verified Results

- Verifies **CVE-2026-21885** (`GHSA-xwh2-742g-w3wp`, Miniflux `<= 2.2.15`), `MEDIA_PROXY_MODE` SSRF posture, parsed URL hostnames, `ADMIN_PASSWORD` entropy, and port exposure.
- **4/4 unit & red-team bypass tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P09` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent security red-team reviewer (R4)) followed by targeted fixes: Replaced substring URL check with `urllib.parse.urlparse(url).hostname` (blocking `http://evil.com/?localhost`), fixed digest/pre-release semver parsing, exact loopback & `network_mode: host` checks, `user: root`, Compose-over-.env precedence, and SARIF 2.1.0 rules metadata.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
