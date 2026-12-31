# Authelia Offline Config & Compose Security Auditor (CVE-2026-33525 / GHSA-gmfg-3v4q-9qr4)

- **Batch / Slot**: `20261231-g32v` / `P06`
- **Category**: `C` (Real-Demand Utility)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Offline static security auditor for Authelia Docker Compose and configuration.yml/.yaml deployments targeting CVE-2026-33525 (XSS in 4.39.15 when CSP is disabled/weakened; fixed in 4.39.16) plus JWT/session/storage encryption key and access_control hygiene.

## Core Mechanism
Line-preserving YAML AST auditor across docker-compose.yml and configuration.yml/.yaml with *_FILE secret suppression, weakened csp_template detection, same_site=none checks, default_policy=bypass detection, and SARIF 2.1.0 reporting.

## Reference Projects & Gap Analysis
- https://github.com/authelia/authelia/security/advisories/GHSA-gmfg-3v4q-9qr4
- https://github.com/advisories/GHSA-gmfg-3v4q-9qr4
- https://github.com/authelia/authelia
- https://github.com/projectdiscovery/nuclei-templates/blob/main/TEMPLATES-STATS.json

**Gap Analysis**: Authelia's built-in config validator checks schema syntax rather than CVE-2026-33525 image/CSP exposure combinations or Compose port bindings. This auditor correlates Compose image tags with configuration.yml CSP directives and secret strength in one offline SARIF 2.1.0 pass.

## V2 Remediation Highlights
Added configuration.yaml extension support, *_FILE Docker secret FP suppression, exact YAML line numbers in SARIF output, digest-pinned tag parsing, and digit-only weak secret rejection.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
