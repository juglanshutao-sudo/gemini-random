# Penpot Offline Security Auditor (CVE-2026-105694 / CVE-2026-111497, Flags, SVG & SMTP)

- **Batch / Slot**: `20261231-g29r` / `P06`
- **Category**: `C` (Real-Demand Utility)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## Overview

Offline security auditor for Penpot self-hosted deployments targeting CVE-2026-105694 (GHSA-4mmc-j8rh-74pf) and CVE-2026-111497 (GHSA-9wg6-cgj3-jccq), PENPOT_FLAGS conflicts, secret entropy, SMTP TLS/SSL, and container hardening.

## Core Mechanism

Last-flag-wins whitespace/comma PENPOT_FLAGS resolver, per-service port scoping (preventing reverse-proxy port 80 false positives), SMTP TLS/SSL/password checks, and SARIF 2.1.0 output.

## Key V2 Adversarial Review Remediations

Fixed comma-separated PENPOT_FLAGS and last-flag-wins bypasses, added PENPOT-007/008 SMTP TLS/password rules, and scoped port 80/9001 checks to Penpot services.

## Verified Reference Projects & Gap Analysis

- https://github.com/penpot/penpot/security/advisories
- https://github.com/penpot/penpot
- https://github.com/open-webui/open-webui

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
