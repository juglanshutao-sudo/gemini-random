# Ghost config.production.json Security Auditor (SARIF 2.1.0)

- **Batch / Slot**: `20261231-g23c` / `P07`
- **Domain**: `C` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Offline CLI security auditor for Ghost config.production.json auditing TLS URLs, 0.0.0.0 binding, brute-force spam protection, DB SSL/password, and SMTP TLS certificate verification.

## V2 Adversarial Review & Remediation Highlights
Added real line-number tracking for JSON keys; guarded malformed JSON and non-dict fields; fixed urlparse localhost bypass; added rejectUnauthorized=false & admin.url checks; eliminated STARTTLS port 587 false positive.
## Verified Reference Projects & Literature
- https://docs.ghost.org/config
- https://docs.ghost.org/security
- https://docs.ghost.org/hosting
- https://docs.ghost.org/install/docker

## Real-Demand Evidence
- https://github.com/advisories/GHSA-w52v-v783-gw97
- https://github.com/advisories/GHSA-cgc2-rcrh-qr5x
- https://github.com/advisories/GHSA-cjc9-q5gf-327p
- https://github.com/TryGhost/Ghost-CLI/security/advisories/GHSA-wjx2-9fpq-8997
- https://github.com/advisories/GHSA-9c9v-w225-v5rg

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
