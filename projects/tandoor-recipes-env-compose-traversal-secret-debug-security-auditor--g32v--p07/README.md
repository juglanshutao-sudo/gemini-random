# Tandoor Recipes Offline Security Auditor (CVE-2026-134834 / GHSA-w2w7-p7v9-3x6r)

- **Batch / Slot**: `20261231-g32v` / `P07`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Offline static security auditor for Tandoor Recipes Docker Compose and .env deployments targeting CVE-2026-134834 (<2.7.4 Nextcloud.get_file path traversal) alongside DEBUG, SECRET_KEY, ALLOWED_HOSTS wildcard, and host-bind exposure.

## Core Mechanism
Line-preserving Compose + .env auditor checking Tandoor version <2.7.4 (with digest & registry-port support), ALLOWED_HOSTS wildcard and *.subdomain bypasses, Django DEBUG/SECRET_KEY/POSTGRES_PASSWORD hygiene, and SARIF 2.1.0 CI exit codes.

## Reference Projects & Gap Analysis
- https://nvd.nist.gov/vuln/detail/CVE-2026-134834
- https://github.com/advisories/GHSA-w2w7-p7v9-3x6r
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Standard Django deployment checks only run inside a live container and do not audit Docker image tags for CVE-2026-134834 or Compose port bindings. This offline auditor validates both image vulnerability status and runtime env hardening pre-deploy.

## V2 Remediation Highlights
Added *.subdomain wildcard detection in ALLOWED_HOSTS, digest-pinned tag extraction, compose.override.yml loading, *_FILE secret awareness, exact SARIF line numbers, and low-entropy secret checks.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
