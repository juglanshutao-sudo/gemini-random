# Forgejo Offline Env & Compose Security Auditor (SARIF)

- **Batch / Slot**: `20261231-g28q` / `P06`
- **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/auditor.py`

## Overview
Offline static security auditor for Forgejo Docker Compose and .env deployments with SARIF 2.1.0 output, grounded in actively exploited CVE-2026-159194 (CVSS 9.9, fixed 17.0.5 / 15.0.15) and CVE-2026-82556.

## Core Mechanism
Branch-aware semver auditing for 15.x/17.x, INI boolean parsing (yes/on/no/off), comma-separated webhook SSRF allowlist audit, Actions+open-registration escalation check, COOKIE_SECURE/INSTALL_LOCK/SSH checks, and SARIF 2.1.0.

## Key Empirical / Functional Findings
Flags unpatched Forgejo (< 15.0.15 or 16.x or < 17.0.5), multi-entry webhook SSRF lists (169.254.169.254, private), Actions+open registration, insecure cookies, and unpinned images with zero false positives on hardened 17.0.5.

## Reference Projects & Gap Analysis
- https://www.tuskira.ai/advisories/cve-2026-159194
- https://github.com/advisories/GHSA-qcr2-8wjw-w786
- https://github.com/go-gitea/gitea

**Gap Analysis**: Standard container scanners do not correlate Forgejo Actions enablement with open user registration or parse comma-separated FORGEJO__webhook__ALLOWED_HOST_LIST SSRF entries; this tool models Forgejo's INI env mapping directly.

## Verification & Independent Review
- **Reviewers**: 1 independent security red-team reviewer (R4)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
