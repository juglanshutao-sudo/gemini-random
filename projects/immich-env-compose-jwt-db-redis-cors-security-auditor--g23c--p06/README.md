# Immich .env & docker-compose.yml Security Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g23c` / `P06`
- **Domain**: `C` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Offline CLI security auditor for Immich .env & docker-compose.yml checking JWT_SECRET presence/entropy, DB/Redis credentials, multi-CIDR trusted proxies, unpinned image tags, and exposed DB ports.

## V2 Adversarial Review & Remediation Highlights
Closed fail-open JWT_SECRET bug when missing/empty; parsed comma-separated IPv4/IPv6 CIDRs (catching ::/0); added REDIS_PASSWORD and docker-compose exposed port checks + full CLI & SARIF 2.1.0 catalog.
## Verified Reference Projects & Literature
- https://docs.immich.app/install/environment-variables/
- https://docs.immich.app/install/docker-compose
- https://docs.immich.app/administration/reverse-proxy/
- https://docs.immich.app/guides/remote-access

## Real-Demand Evidence
- https://github.com/immich-app/immich/security/advisories/GHSA-q89f-h332-8q2h
- https://github.com/immich-app/immich/security/advisories/GHSA-24fq-72x8-v7hm
- https://nvd.nist.gov/vuln/detail/CVE-2026-53662
- https://nvd.nist.gov/vuln/detail/CVE-2025-43856

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
