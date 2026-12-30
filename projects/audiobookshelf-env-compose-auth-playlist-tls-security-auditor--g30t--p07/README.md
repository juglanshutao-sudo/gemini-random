# Audiobookshelf Offline Compose/.env Security & CVE-2026-160953 Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g30t` / `P07`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/cli.py`

## Overview

Offline static security auditor for Audiobookshelf Docker Compose and .env deployments detecting CVE-2026-160953 (< 2.39.0 playlist addBatch cross-library leak), Docker socket/host root mounts (`//:/host`, `/run/docker.sock`), and public exposure with SARIF 2.1.0 output.

## Core Mechanism

Normalized host volume path auditing (catching `//`, `/run/docker.sock`, `/var/run/docker.sock`), semver/digest CVE-2026-160953 matching, exact loopback port validation, and SARIF 2.1.0 output.

## Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-c3m6-6c3g-m75c
- https://github.com/audiobookshelf/audiobookshelf/releases/tag/v2.39.0
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Media server Compose templates frequently mount overly broad host paths or run unpatched releases exposed on LAN/WAN. This offline auditor checks CVE-2026-160953 alongside normalized host-mount, Docker-socket, root-user, and loopback exposure rules.

## Key Verified Results

- Verifies **CVE-2026-160953** (`GHSA-c3m6-6c3g-m75c`, Audiobookshelf `< 2.39.0`), dangerous host/Docker-socket mounts, `user: root`, and non-loopback ports.
- **4/4 unit & red-team bypass tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P07` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent security red-team reviewer (R4)) followed by targeted fixes: Added `posixpath.normpath` host-mount auditing catching `//:/host` and `/run/docker.sock`, tightened exact loopback (`127.0.0.1`/`::1`/`localhost`) so `127.0.0.10` is flagged, fixed digest/pre-release semver parsing, Compose-over-.env precedence, and SARIF 2.1.0 rules metadata.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
