# Strapi .env JWT, Admin & CORS Security Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g23c` / `P08`
- **Domain**: `C` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Offline CLI security auditor for Strapi .env files validating per-key APP_KEYS strength, API/Admin/JWT/Transfer salts, NODE_ENV, DB SSL/TLS, and wildcard CORS.

## V2 Adversarial Review & Remediation Highlights
Closed per-key APP_KEYS bypass ('a,b,c,d,e,f,g,h,i'); added TRANSFER_TOKEN_SALT, DATABASE_SSL_REJECT_UNAUTHORIZED, and CORS_ORIGIN checks; normalized boolean variants (no/off/0); added CLI & SARIF 2.1.0.
## Verified Reference Projects & Literature
- https://docs.strapi.io/cms/configurations/environment
- https://docs.strapi.io/cms/installation/docker
- https://docs.strapi.io/cms/features/users-permissions
- https://docs.strapi.io/cms/configurations/database

## Real-Demand Evidence
- https://github.com/advisories/GHSA-rjg2-95x7-8qmx
- https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-2025-64526-cve-2026-22599-cve-2026-22706-cve-2026-22707-and-cve-2026-27886
- https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-october-2025
- https://strapi.io/blog/security-disclosure-of-vulnerabilities-cve-sept-2023

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
