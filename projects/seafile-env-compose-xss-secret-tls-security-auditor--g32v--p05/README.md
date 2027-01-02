# Seafile Server Offline Security Auditor (CVE-2026-30587 / GHSA-rqj3-x344-qvxc)

- **Batch / Slot**: `20261231-g32v` / `P05`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Offline static security auditor for Seafile Server & Seadoc Docker Compose, .env, and seahub_settings.py deployments targeting CVE-2026-30587 (Seadoc WebSocket Stored XSS in <=13.0.15 / <=13.0.16-pro / <=12.0.14) with SARIF 2.1.0 output and --fail-on CI gating.

## Core Mechanism
Line-preserving PyYAML compose parser supporting compose.override.yml, digest-pinned and registry-port image tag extraction, Pro-edition version detection, *_FILE Docker secret awareness, low-entropy/digit-only secret rejection, and 9 Seafile/Seahub security rules.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-rqj3-x344-qvxc
- https://app.opencve.io/cve/CVE-2026-30587
- https://github.com/haiwen/seafile
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Live scanners like Nuclei require network access and active probing, missing pre-deployment Compose/seahub_settings.py misconfigurations (weak JWT_PRIVATE_KEY, HTTP plaintext transport, Seahub DEBUG=True). This offline CI auditor catches CVE-2026-30587 exposure and secret hygiene issues before containers start.

## V2 Remediation Highlights
Fixed @sha256 digest tag stripping and seafile-pro-mc edition detection, added yaml.compose line tracking, compose.override.yml support, *_FILE secret FP suppression, comment-aware seahub_settings.py parsing, and digit-only low-entropy JWT key rejection.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
