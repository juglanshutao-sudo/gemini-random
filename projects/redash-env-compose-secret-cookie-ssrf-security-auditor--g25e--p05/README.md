# Redash .env & Docker Compose Offline Security Auditor (SARIF 2.1.0)

> Batch `20261231-g25e` · Slot `P05` · Domain `C` · Category `real_demand` · Stage `V3`

## Overview
Offline static security auditor for self-hosted Redash .env and docker-compose.yml deployments detecting weak/missing REDASH_COOKIE_SECRET & REDASH_SECRET_KEY, disabled SSRF private-IP blocking, plaintext HTTP, insecure cookies, wildcard ports, and unpinned images with SARIF 2.1.0 output.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/auditor.py /path/to/.env --format sarif
```

## V2 Adversarial Review Highlights

- Replaced flat line-regex parser with service-scoped Docker Compose parser so a later service cannot overwrite a vulnerable primary service key.
- Added proper quote/inline-comment stripping, ${VAR:-default} expansion, ports: 0.0.0.0 exposure detection, and comment-aware unpinned image detection.
- Flagged missing REDASH_SECRET_KEY (REDASH-002), emitted full SARIF 2.1.0 rule catalog with security-severity & uriBaseId, and returned exit code 2 on nonexistent CLI paths.

## Authoritative References

- [NVD CVE-2026-77371 (Redash DuckDB arbitrary file read exposing REDASH_COOKIE_SECRET / REDASH_SECRET_KEY)](https://nvd.nist.gov/vuln/detail/CVE-2026-77371)
- [GHSA-m723-r867-wfgw / CVE-2026-76083 (Redash JSON data source SSRF & Basic Auth forwarding)](https://github.com/getredash/redash/security/advisories/GHSA-m723-r867-wfgw)
- [Redash Official Docs — Secret Keys in Redash](https://redash.io/help/open-source/admin-guide/secrets/)
- [Redash Official Docs — Setting up a Redash Instance](https://redash.io/help/open-source/setup/)
