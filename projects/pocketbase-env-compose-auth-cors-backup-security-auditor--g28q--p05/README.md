# PocketBase Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g28q` / `P05`
- **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/auditor.py`

## Overview
Offline static security auditor for PocketBase Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in CVE-2026-82410 (GHSA-84vh-m24q-wjjx, fixed 0.39.7) and GHSA-pq7p-mc74-g65w.

## Core Mechanism
Zero-dependency Compose/env parser with command-flag inspection (--origins=*, --dev), strict 64-hex @sha256 digest & floating-tag validation, plaintext HTTP S3 backup detection, container escape checks, and deduplicated SARIF 2.1.0 output.

## Key Empirical / Functional Findings
Accurately detects vulnerable PocketBase < 0.39.7, forged digests, --origins=*/--dev CLI flags, plaintext S3 backup endpoints, host root mounts, and emits deduplicated SARIF 2.1.0 with security-severity scores.

## Reference Projects & Gap Analysis
- https://github.com/advisories/GHSA-84vh-m24q-wjjx
- https://github.com/pocketbase/pocketbase/security/advisories
- https://github.com/pocketbase/pocketbase

**Gap Analysis**: Generic IaC scanners miss PocketBase-specific runtime flags (--origins=*, --dev), PB_ENCRYPTION_KEY entropy, plaintext S3 backup endpoints, and version pinning against CVE-2026-82410; this offline auditor covers all of them with SARIF 2.1.0.

## Verification & Independent Review
- **Reviewers**: 1 independent security red-team reviewer (R4)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
