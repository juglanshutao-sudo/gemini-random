# Paperless-ngx .env & docker-compose.yml Security Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g23c` / `P05`
- **Domain**: `C` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Offline CLI security auditor for Paperless-ngx .env & docker-compose.yml covering secret entropy, auto-login, HTTP Remote-User auth, OCR/Tika endpoints, and public DB/Redis ports with SARIF 2.1.0 output.

## V2 Adversarial Review & Remediation Highlights
Added argparse CLI (--format sarif|json, --fail-on, exit codes); replaced substring localhost check with urlparse hostname allowlist; added Shannon entropy + docker-compose/OCR/Remote-User rules; hardened .env parser for # inside passwords.
## Verified Reference Projects & Literature
- https://docs.paperless-ngx.com/configuration/
- https://docs.paperless-ngx.com/setup/
- https://docs.paperless-ngx.com/migration-v3/
- https://docs.paperless-ngx.com/authentication/

## Real-Demand Evidence
- https://github.com/advisories/GHSA-666w-8983-6664
- https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-24x5-wp64-9fcc
- https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-g6fw-vp8x-gr4j
- https://github.com/paperless-ngx/paperless-ngx/security/advisories/GHSA-72w4-hxqq-c256

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
