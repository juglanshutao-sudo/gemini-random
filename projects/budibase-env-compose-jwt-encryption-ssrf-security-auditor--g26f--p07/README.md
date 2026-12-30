# Budibase Offline .env & Docker Compose Security Auditor (SARIF 2.1.0)

**Batch**: `20261231-g26f` | **Slot**: `P07` | **Domain**: `C` | **Category**: `real_demand` | **Status**: `V3`

## Overview
Offline security auditor for self-hosted Budibase deployments auditing JWT_SECRET, INTERNAL_API_KEY, API_ENCRYPTION_KEY, OIDC email linking, SSRF BLACKLIST_IPS completeness, container escapes, and vulnerable image tags (< 3.33.4).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R4 (Security Red-Team)

- Added BUDI-009 for unpinned :latest / missing tags and fixed pre-release semver comparison so 3.33.4-rc.1 is flagged.
- Tightened BLACKLIST_IPS check to require both cloud metadata (169.254.169.254) and loopback (127.0.0.0/8) entries, plus env_file & container-escape checks.

## Verified References
- [NVD — CVE-2026-31818 (Budibase SSRF IP Blacklist Bypass)](https://nvd.nist.gov/vuln/detail/CVE-2026-31818)
- [NVD — CVE-2026-35216 (Budibase Unauthenticated RCE)](https://nvd.nist.gov/vuln/detail/CVE-2026-35216)
- [GitHub Advisory — GHSA-pqcr-jmfv-c9cp (Budibase PWA ZIP Path Traversal)](https://github.com/Budibase/budibase/security/advisories/GHSA-pqcr-jmfv-c9cp)
- [Budibase Docs — Hosting Settings](https://docs.budibase.com/docs/hosting-settings)
- [Budibase Docs — Docker Self-Hosting](https://docs.budibase.com/docs/docker)
