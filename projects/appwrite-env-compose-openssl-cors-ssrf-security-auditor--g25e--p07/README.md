# Appwrite .env & Docker Compose Offline Security Auditor (SARIF 2.1.0)

> Batch `20261231-g25e` · Slot `P07` · Domain `C` · Category `real_demand` · Stage `V3`

## Overview
Offline static security auditor for self-hosted Appwrite stacks checking _APP_OPENSSL_KEY_V1, HTTPS/abuse enforcement, wildcard CORS & console IP whitelists, SSRF/router protection, DB passwords, wildcard ports, and unpinned images with SARIF 2.1.0 output.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/auditor.py /path/to/.env --format sarif
```

## V2 Adversarial Review Highlights

- Closed R4 P0 scope gap by implementing explicit CORS / Console IP whitelist rules (APPWRITE-005) and SSRF / Router protection rules (APPWRITE-006) grounded in CVE-2026-108770 & CVE-2023-27159.
- Eliminated false positives on ${FORCE_HTTPS:-enabled} via ${VAR:-default} expansion and upgraded to service-scoped Compose parsing + ports: checks.
- Emitted full SARIF 2.1.0 rule catalog and strict CLI error exit codes.

## Authoritative References

- [NVD CVE-2026-108770 (Appwrite Browser Screenshot Service SSRF)](https://nvd.nist.gov/vuln/detail/CVE-2026-108770)
- [NVD CVE-2026-89036 (Appwrite providerRootDirectory argument injection RCE)](https://nvd.nist.gov/vuln/detail/CVE-2026-89036)
- [NVD CVE-2023-27159 (Appwrite /v1/avatars/favicon SSRF)](https://nvd.nist.gov/vuln/detail/CVE-2023-27159)
- [Appwrite Official Docs — Production Security](https://appwrite.io/docs/advanced/self-hosting/production/security)
