# Navidrome Offline Compose/.env Security & CVE-2026-25579 Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g30t` / `P08`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/cli.py`

## Overview

Offline static security auditor for Navidrome Docker Compose and .env deployments detecting CVE-2026-25579 (< 0.60.0 /rest/getCoverArt & /share/img DoS), unbounded `ND_IMAGECACHESIZE` (e.g. `999GB`), reverse-proxy auth trust CIDRs (`0.0.0.0/1`), and public exposure.

## Core Mechanism

Byte-unit parser for `ND_IMAGECACHESIZE` (`MB`/`GB`/`TB`), IP/CIDR prefix-length audit for `ND_REVERSEPROXYWHITELIST`, semver/digest CVE-2026-25579 check, and SARIF 2.1.0 output.

## Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-hrr4-3wgr-68x3
- https://github.com/navidrome/navidrome
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Generic Docker linters do not parse Navidrome's `ND_IMAGECACHESIZE` byte units or `ND_REVERSEPROXYWHITELIST` CIDR prefix widths. This offline auditor directly prevents CVE-2026-25579 cover-art DoS and reverse-proxy auth spoofing in CI.

## Key Verified Results

- Verifies **CVE-2026-25579** (`GHSA-hrr4-3wgr-68x3`, Navidrome `< 0.60.0`), `ND_REVERSEPROXYWHITELIST` CIDR breadth, `ND_IMAGECACHESIZE` cap, `user: root`, and port exposure.
- **4/4 unit & red-team bypass tests passing**.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P08` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent security red-team reviewer (R4)) followed by targeted fixes: Added `ipaddress.ip_network` prefix-width check catching `0.0.0.0/1` and broad CIDRs, added byte-unit parser catching `999GB` `ND_IMAGECACHESIZE`, fixed digest/pre-release semver parsing, exact loopback checks, `user: root` audit, and SARIF 2.1.0 rules metadata.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
