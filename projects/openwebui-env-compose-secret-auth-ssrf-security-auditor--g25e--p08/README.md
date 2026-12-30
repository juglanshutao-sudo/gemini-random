# Open WebUI .env & Docker Compose Offline Security Auditor (SARIF 2.1.0)

> Batch `20261231-g25e` · Slot `P08` · Domain `C` · Category `real_demand` · Stage `V3`

## Overview
Offline static security auditor for self-hosted Open WebUI deployments auditing WEBUI_SECRET_KEY, WEBUI_AUTH, wildcard/HTTP CORS, admin default role with implicit open signup, RAG web-loader SSRF/SSL toggles, session cookies, wildcard ports, and unpinned :main/:latest images.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/auditor.py /path/to/.env --format sarif
```

## V2 Adversarial Review Highlights

- Fixed OPENWEBUI-004 false negative when ENABLE_SIGNUP is omitted (defaults open) alongside DEFAULT_USER_ROLE=admin.
- Added plaintext HTTP CORS origin detection, RAG/web-loader SSRF/SSL rules (CVE-2025-65958), and unpinned :main/:latest image checks.
- Upgraded to service-scoped Compose parser, ${VAR:-default} expansion, wildcard ports: checks, and full SARIF 2.1.0 rule catalog.

## Authoritative References

- [NVD CVE-2025-65958 (Open WebUI authenticated SSRF)](https://nvd.nist.gov/vuln/detail/CVE-2025-65958)
- [GHSA-rh5x-h6pp-cjj6 (Open WebUI SSRF redirect bypass)](https://github.com/open-webui/open-webui/security/advisories/GHSA-rh5x-h6pp-cjj6)
- [GHSA-6xcp-7mpr-m7wm (Open WebUI CORS misconfiguration GHSL-2024-174)](https://github.com/open-webui/open-webui/security/advisories/GHSA-6xcp-7mpr-m7wm)
- [Open WebUI Official Docs — Hardening Open WebUI](https://docs.openwebui.com/getting-started/advanced-topics/hardening/)
