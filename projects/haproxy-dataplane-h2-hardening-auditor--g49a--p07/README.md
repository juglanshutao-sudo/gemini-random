# HAProxy & Data Plane API Hardening Auditor (CVE-2026-109575 / CVE-2026-110353)

- **Batch / Slot**: `20270101-g49a` / `P07`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency offline security auditor for `haproxy.cfg` and Data Plane API configs detecting CVE-2026-109575 (CVSS 9.8 Data Plane API mTLS + HTTP/UNIX listener auth bypass), CVE-2026-110353 (CVSS 7.5 HAProxy HTTP/2 truncated PING DoS), weak TLS, and section-scoped `stats auth` issues, emitting JSON and SARIF 2.1.0.

## Public Real-Demand Evidence (2026 CVE)
- https://www.haproxy.com/blog/october-2026-cve-security-bulletin
- https://www.cve.org/CVERecord?id=CVE-2026-110353

## Reference Projects & Gap Analysis
- [HAProxy -c (built-in config check)](https://github.com/haproxy/haproxy) — **Gap**: Checks syntax only and does not audit CVE-2026-109575 Data Plane API listener combinations or CVE-2026-110353 HTTP/2 version exposure.
- [Trivy Misconfiguration Scanner](https://github.com/aquasecurity/trivy) — **Gap**: Does not provide HAProxy section-scoped `stats auth` / `no stats auth` parsing or 2026 Data Plane API mTLS bypass rules.
- [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/) — **Gap**: Generates baseline TLS snippets rather than auditing existing HAProxy configs and emitting SARIF 2.1.0 findings.

## V2 Verified Highlights & Remediation
- Detects CVE-2026-109575 (Data Plane API 2.2.0..3.4.3 with mTLS + HTTP/UNIX listener) and CVE-2026-110353 (HAProxy 3.2..3.4.5 < 3.4.6 with HTTP/2 binds), including prerelease boundaries.
- R4 V2 hardening: section-scoped `stats enable` / `stats auth` / `no stats auth` tracking, quote-aware inline `#` comment stripping, and whitespace-only credential checks.
- Emits JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/auditor.py samples/insecure_haproxy.cfg --format sarif
```

## Review & Verification
- **Adversarial Review**: R4 (Security Auditors QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
