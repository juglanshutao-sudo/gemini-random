# Umami Analytics Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g28q` / `P07`
- **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/auditor.py`

## Overview
Offline static security auditor for Umami Analytics Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in CVE-2026-156837 (fixed 3.5.1) and CVE-2026-121582 (GHSA-8rw7-67fx-hqj4).

## Core Mechanism
DB-prefix-aware image tag normalization (postgresql-/mysql-vX.Y.Z), APP_SECRET entropy & repetition audit, DATABASE_URL TLS downgrade & weak credential detection, wildcard CORS, and SARIF 2.1.0.

## Key Empirical / Functional Findings
Accurately flags `postgresql-v3.5.0` (< 3.5.1), repeated-char `APP_SECRET`, `sslmode=prefer`/`disable`, scheme-wildcard `ALLOWED_ORIGINS`, and `DISABLE_LOGIN=true` while passing hardened `postgresql-v3.5.1` cleanly.

## Reference Projects & Gap Analysis
- https://www.ox.security/ox-radar/cve/CVE-2026-156837/
- https://github.com/advisories/GHSA-8rw7-67fx-hqj4
- https://github.com/umami-software/umami

**Gap Analysis**: Umami ships prefixed tags like `postgresql-v3.5.0` that break naive semver parsers and uses `DATABASE_URL` query parameters for TLS; this auditor handles both offline with zero external dependencies.

## Verification & Independent Review
- **Reviewers**: 1 independent security red-team reviewer (R4)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
