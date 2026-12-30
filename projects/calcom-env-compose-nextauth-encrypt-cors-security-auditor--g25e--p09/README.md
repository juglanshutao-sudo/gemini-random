# Cal.com .env & Docker Compose Offline Security Auditor (SARIF 2.1.0)

> Batch `20261231-g25e` · Slot `P09` · Domain `C` · Category `real_demand` · Stage `V3`

## Overview
Offline static security auditor for self-hosted Cal.com / Cal.diy deployments auditing NEXTAUTH_SECRET, 24+ byte CALENDSO_ENCRYPTION_KEY, NODE_TLS_REJECT_UNAUTHORIZED=0, HTTP URLs, wildcard CORS, unsafe-eval CSP, DB TLS downgrades, wildcard ports, and unpinned images.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/auditor.py /path/to/.env --format sarif
```

## V2 Adversarial Review Highlights

- Closed R4 P1 scope gaps by adding explicit CORS rules (CALCOM-005), Compose image pinning (CALCOM-009), unsafe-eval CSP detection, and 24-char minimum on CALENDSO_ENCRYPTION_KEY.
- Expanded DATABASE_URL TLS check to flag sslmode=allow and sslmode=prefer alongside disable.
- Upgraded to service-scoped Compose parser, ${VAR:-default} expansion, wildcard ports: checks, and full SARIF 2.1.0 rule catalog.

## Authoritative References

- [NVD CVE-2025-66489 (Cal.com credentials login TOTP auth bypass)](https://nvd.nist.gov/vuln/detail/CVE-2025-66489)
- [NVD CVE-2026-9304 (Cal.diy validateUrlForSSRF flaw)](https://nvd.nist.gov/vuln/detail/CVE-2026-9304)
- [GHSA-cpf2-q635-xrwx / CVE-2023-37919 (Cal.com sessions not expired after 2FA)](https://github.com/calcom/cal.com/security/advisories/GHSA-cpf2-q635-xrwx)
- [Cal.diy Official Docs — Self-Hosting Troubleshooting](https://cal.com/docs/self-hosting/troubleshooting)
