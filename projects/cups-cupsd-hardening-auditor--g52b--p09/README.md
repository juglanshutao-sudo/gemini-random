# CUPS cupsd.conf Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

**Batch**: `20270102-g52b` | **Slot**: `P09` | **Category**: `E` | **Status**: `V3`

## Overview
Offline static security auditor for CUPS cupsd.conf files detecting unpatched CVE-2026-107888, CVE-2026-34980, and CVE-2026-27447 versions, network-exposed Port/Listen directives, unrestricted Allow all / Allow from all / Allow 0.0.0.0/0 blocks, BrowseRemoteProtocols exposure, and missing TLS/Admin auth, emitting JSON or SARIF 2.1.0.

## Key Result
Detects all 6 CUPS misconfigurations and 2026 CVE exposures on sample cupsd.conf (exit code 2, 6 SARIF rules/6 results) and passes hardened loopback-only configs with 0 findings.

## Public 2026 CVE Evidence
- CVE-2026-107888 (CUPS vulnerability): https://www.sentinelone.com/vulnerability-database/cve-2026-107888/
- CVE-2026-34980 (CUPS vulnerability): https://access.redhat.com/security/cve/cve-2026-34980
- CVE-2026-27447 (CUPS vulnerability): https://nvd.nist.gov/vuln/detail/CVE-2026-27447

## Reference Projects & Gap Analysis
- [OpenPrinting CUPS cupsd.conf Reference](https://openprinting.github.io/cups/doc/man-cupsd.conf.html) — *Gap*: Specifies Apache-like Location/Listen syntax without automated security policy enforcement or 2026 CVE gating.
- [Red Hat Security Advisory / CVE Database (CUPS)](https://access.redhat.com/security/cve/cve-2026-34980) — *Gap*: Tracks RPM package fixes but does not lint custom cupsd.conf Port/Allow/Browsing exposures in CI.
- [CIS Distribution Independent Linux Benchmark (CUPS)](https://www.cisecurity.org/cis-benchmarks) — *Gap*: Recommends disabling CUPS entirely rather than auditing active print servers with granular SARIF rules.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + SARIF 2.1.0 CLI rc=2 (6 rules/6 results)
- **Review Summary**: Audited by R4 Security QA. V2 added Port <N> (e.g. Port 8631), Listen 0.0.0.0, Allow from all, and Allow 0.0.0.0/0 detection, inline comment normalization, and closed file handles (0 ResourceWarnings).
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
