# NocoDB .env & Docker Compose Offline Security Auditor (SARIF 2.1.0)

> Batch `20261231-g25e` · Slot `P06` · Domain `C` · Category `real_demand` · Stage `V3`

## Overview
Offline static security auditor for self-hosted NocoDB deployments auditing NC_AUTH_JWT_SECRET strength, wildcard CORS, attachment access controls, SQLite production exposure, DB TLS downgrade (sslmode=disable/allow/prefer), wildcard ports, and unpinned images with SARIF 2.1.0 output.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/auditor.py /path/to/.env --format sarif
```

## V2 Adversarial Review Highlights

- Upgraded to service-scoped Compose parser with ${VAR:-default} expansion, hyphenated placeholder secret detection, and wildcard ports: checks.
- Added sslmode=allow/prefer DB TLS downgrade checks, CVE-2026-53929 attachment access control rule, and comment-aware unpinned image detection.
- Emitted complete SARIF 2.1.0 driver rule catalog and non-zero exit code on missing CLI paths.

## Authoritative References

- [NVD CVE-2026-47385 / GHSA-wvqj-9wv4-7ff5 (NocoDB SQLite path traversal)](https://nvd.nist.gov/vuln/detail/CVE-2026-47385)
- [GHSA-6mhr-74x2-98v9 / CVE-2026-53929 (NocoDB NC_SECURE_ATTACHMENTS inline XSS stealing JWT)](https://github.com/nocodb/nocodb/security/advisories/GHSA-6mhr-74x2-98v9)
- [NocoDB Official Docs — Environment Variables](https://nocodb.com/docs/self-hosting/environment-variables)
- [NocoDB Official Docs — Self-Hosting](https://nocodb.com/docs/self-hosting)
