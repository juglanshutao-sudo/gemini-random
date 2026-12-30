# Plane Offline .env & Docker Compose Security Auditor (SARIF 2.1.0)

**Batch**: `20261231-g26f` | **Slot**: `P06` | **Domain**: `C` | **Category**: `real_demand` | **Status**: `V3`

## Overview
Offline security auditor for self-hosted Plane (makeplane/plane) stacks checking SECRET_KEY, DEBUG, wildcard CORS, SSL_VERIFY, TRUSTED_PROXIES CIDRs, container escapes, and vulnerable image tags (< v1.5.2).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R4 (Security Red-Team)

- Added PLANE-009 to flag unpinned :latest / untagged images and fixed pre-release semver comparison (-rc/-alpha).
- Hardened TRUSTED_PROXIES to flag 0.0.0.0/0 and ::/0 CIDRs, added env_file support, IPv6 port handling, and container-escape checks.

## Verified References
- [NVD — CVE-2024-31461 (Plane Critical SSRF)](https://nvd.nist.gov/vuln/detail/CVE-2024-31461)
- [NVD — CVE-2026-155669 (Plane Admin Invite Token Exposure)](https://nvd.nist.gov/vuln/detail/CVE-2026-155669)
- [NVD — CVE-2026-111869 (Plane API Endpoint Vulnerability)](https://nvd.nist.gov/vuln/detail/CVE-2026-111869)
- [Plane Docs — Environment Variables](https://developers.plane.so/self-hosting/govern/environment-variables)
- [Plane Docs — Docker Compose Self-Hosting](https://developers.plane.so/self-hosting/methods/docker-compose)
