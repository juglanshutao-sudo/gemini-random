# DocuSeal Offline .env & Docker Compose Security Auditor (SARIF 2.1.0)

**Batch**: `20261231-g26f` | **Slot**: `P09` | **Domain**: `C` | **Category**: `real_demand` | **Status**: `V3`

## Overview
Offline security auditor for self-hosted DocuSeal stacks auditing SECRET_KEY_BASE, FORCE_SSL, HOST scheme, signed URL expiry bounds, SMTP STARTTLS/verification, webhook SSRF targets, container escapes, and vulnerable tags (< 3.3.8).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R4 (Security Red-Team)

- Added DOCU-008 SSRF check for internal/metadata WEBHOOK_URL/CALLBACK_URL targets and DOCU-009 for unpinned :latest tags.
- Hardened DOCU-004 to flag malformed or <= 0 FILE_URLS_EXPIRE_MINUTES, expanded DOCU-005 to flag disabled STARTTLS/peer verification, and redacted raw HOST values.

## Verified References
- [NVD — CVE-2024-52277 (DocuSeal UI Misrepresentation / Spoofing)](https://nvd.nist.gov/vuln/detail/cve-2024-52277)
- [GitHub Advisory — GHSA-78g6-f52x-q3jx (DocuSeal Pre-Auth DoS)](https://github.com/docusealco/docuseal/security/advisories/GHSA-78g6-f52x-q3jx)
- [DocuSeal Docs — Configuring via Environment Variables](https://www.docuseal.com/docs/configuring-docuseal-via-environment-variables)
- [DocuSeal Security Overview](https://www.docuseal.com/security)
