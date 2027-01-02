# Review Log — P08 Kong Gateway HTTP/2 Bomb Hardening Auditor

## Independent Adversarial Review (R4 — Security Auditors QA)
- [P0] Wildcard listeners like `*:8443`, `:::8001`, and `[::0]:8001` bypassed exposed-bind detection.
- [P0] Inline `#` comments corrupted `kong.conf` values; prerelease versions (`3.14.0.6-rc1`) bypassed the patched-version check.
- [P1] Duplicate keys did not enforce last-write-wins cleanly.

## V2 Remediation & Verification
- Added comprehensive wildcard listener matcher covering `0.0.0.0`, `*:<port>`, `[::]`, `[::0]`, `:::<port>`, and bare `::<port>`.
- Added quote-aware inline `#` stripping, prerelease-aware 4-part version comparison, and last-write-wins key handling.
- Verified with expanded unit tests (`unittest`) and CLI SARIF 2.1.0 smoke test (`rc=2`).
