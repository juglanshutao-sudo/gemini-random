# Review Log — P07 HAProxy & Data Plane API Hardening Auditor

## Independent Adversarial Review (R4 — Security Auditors QA)
- [P0] Inline `#` comments on HAProxy directives could corrupt parsed tokens; prerelease versions (`3.4.6-rc1`, `3.4.4-rc1`) bypassed boundary checks.
- [P1] `stats auth` was tracked globally instead of per `frontend`/`listen` section, and `no stats auth` negation was ignored.

## V2 Remediation & Verification
- Added section-scoped state tracking for `frontend`/`listen`/`defaults` blocks so `stats enable`, `stats auth`, and `no stats auth` are evaluated per section.
- Added quote-aware inline `#` stripping and prerelease-aware semver boundary checks.
- Verified with expanded unit tests (`unittest`) and CLI SARIF 2.1.0 smoke test (`rc=2`).
