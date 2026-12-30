# Plausible Analytics Offline .env & Docker Compose Security Auditor (SARIF 2.1.0)

**Batch**: `20261231-g26f` | **Slot**: `P08` | **Domain**: `C` | **Category**: `real_demand` | **Status**: `V3`

## Overview
Offline security auditor for self-hosted Plausible Analytics auditing 64-byte SECRET_KEY_BASE, 32-byte TOTP_VAULT_KEY, parsed BASE_URL TLS, registration controls, ClickHouse/Postgres exposure, and vulnerable image tags (< v3.2.2).

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R4 (Security Red-Team)

- Replaced substring BASE_URL check with urllib.parse.urlparse() to block http://localhost.attacker.com bypasses and prevent credential echoing in findings.
- Raised TOTP_VAULT_KEY check to 43+ chars (32-byte base64), added PLAUS-007 for unpinned :latest tags, env_file support, and container-escape checks.

## Verified References
- [GitHub Advisory — GHSA-mhcv-h7gf-57cf (Plausible Unauthenticated RCE via /storybook)](https://github.com/plausible/analytics/security/advisories/GHSA-mhcv-h7gf-57cf)
- [GitHub Advisory — GHSA-g297-gc38-5wjr (Plausible Forged Pagination Cursor RCE)](https://github.com/plausible/analytics/security/advisories/GHSA-g297-gc38-5wjr)
- [NVD — CVE-2026-119564 (Plausible Invite/Ownership-Transfer Exposure)](https://nvd.nist.gov/vuln/detail/CVE-2026-119564)
- [Plausible Community Edition Wiki — Configuration](https://github.com/plausible/community-edition/wiki/Configuration)
