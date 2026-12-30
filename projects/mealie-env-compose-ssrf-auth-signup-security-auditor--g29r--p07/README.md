# Mealie Offline Security Auditor (CVE-2026-71210 SSRF, Signup, DB & SMTP)

- **Batch / Slot**: `20261231-g29r` / `P07`
- **Category**: `C` (Real-Demand Utility)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/auditor.py`

## Overview

Offline security auditor for Mealie recipe server deployments targeting CVE-2026-71210 (GHSA-q2c2-jwjg-8cxx AsyncSafeTransport SSRF guard bypass), open signup, plaintext BASE_URL, PostgreSQL credentials, and SMTP transport security.

## Core Mechanism

Per-service Compose/env parser with version range verification (< v3.9.2), SSRF surface signup audit, PostgreSQL empty-password detection, SMTP_AUTH_STRATEGY=NONE rule, and SARIF 2.1.0 export.

## Key V2 Adversarial Review Remediations

Replaced V1 dead SMTP branch with active MEALIE-006 rule, added missing POSTGRES_PASSWORD check when DB_ENGINE=postgres, and hardened shared YAML parser.

## Verified Reference Projects & Gap Analysis

- https://github.com/advisories/GHSA-q2c2-jwjg-8cxx
- https://github.com/mealie-recipes/mealie
- https://github.com/dokploy/dokploy

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
