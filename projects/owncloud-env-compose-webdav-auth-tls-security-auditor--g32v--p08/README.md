# ownCloud Server Offline Security Auditor (CVE-2026-84473 / GHSA-394x-x23m-q4f9)

- **Batch / Slot**: `20261231-g32v` / `P08`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Offline static security auditor for ownCloud Server Docker Compose, .env, and config.php deployments targeting CVE-2026-84473 (<=10.16.3 WebDAV authentication/brute-force bypass) with SARIF 2.1.0 output.

## Core Mechanism
Comment-stripped config.php parser detecting disabled brute-force protection, Compose image tag checks (<=10.16.3), OWNCLOUD_TRUSTED_DOMAINS=*, HTTP overwrite protocol, admin password strength, and exact SARIF line mapping.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-394x-x23m-q4f9
- https://github.com/owncloud/core
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: ownCloud's admin panel warnings appear only post-deployment and cannot gate CI pipelines. This offline auditor inspects Compose manifests and config.php statically to flag CVE-2026-84473 and brute-force disabling before rollout.

## V2 Remediation Highlights
Added PHP single-line (//, #) and block (/* ... */) comment stripping to eliminate false positives in config.php, fixed @sha256 digest tag parsing, added exact YAML line numbers, and enhanced weak secret detection.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
