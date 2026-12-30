# Directus .env Secret, CORS & Rate-Limit Security Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g23c` / `P09`
- **Domain**: `C` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Offline CLI security auditor for Directus .env files auditing SECRET/KEY entropy, credentialed wildcard CORS reflection, cookie security flags, rate-limiter enforcement, and bootstrap admin password.

## V2 Adversarial Review & Remediation Highlights
Fixed boolean 1/0/yes/no coercion bypass; added KEY, ADMIN_PASSWORD, PUBLIC_URL, and escalated CORS_CREDENTIALS+CORS_ORIGIN=true/* to CRITICAL; flagged omitted RATE_LIMITER_ENABLED; added CLI & SARIF 2.1.0.
## Verified Reference Projects & Literature
- https://directus.com/docs/configuration/security-limits
- https://directus.io/docs/guides/security/best-practices
- https://directus.com/docs/configuration/intro
- https://directus.com/docs/configuration/auth-sso

## Real-Demand Evidence
- https://github.com/advisories/GHSA-j5h6-vqc3-phqh
- https://github.com/advisories/GHSA-jr94-gj3h-c8rf
- https://github.com/advisories/GHSA-mv33-9f6j-pfmc
- https://github.com/directus/directus/security/advisories

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
