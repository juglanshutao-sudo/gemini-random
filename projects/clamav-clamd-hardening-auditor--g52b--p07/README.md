# ClamAV clamd.conf Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

**Batch**: `20270102-g52b` | **Slot**: `P07` | **Category**: `E` | **Status**: `V3`

## Overview
Offline static security auditor for ClamAV clamd.conf files detecting unpatched CVE-2026-20338, CVE-2026-20213, and CVE-2026-20216 versions, exposed TCPAddr/TCPSocket listeners (including empty TCPAddr), root execution, unbounded MaxScanSize/MaxFileSize limits, and disabled archive/heuristic protections, with JSON and SARIF 2.1.0 output.

## Key Result
Detects all 5 insecure clamd.conf settings and 2026 CVE exposure on sample config (exit code 2, 5 SARIF rules/5 results) and passes hardened configs cleanly.

## Public 2026 CVE Evidence
- CVE-2026-20338 (ClamAV Cisco Security Advisory): https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-clamav-WuuvVd26
- CVE-2026-20213 (ClamAV vulnerability): https://www.sentinelone.com/vulnerability-database/cve-2026-20213/
- CVE-2026-20216 (ClamAV vulnerability): https://nvd.nist.gov/vuln/detail/CVE-2026-20216

## Reference Projects & Gap Analysis
- [ClamAV Official Configuration Reference (clamd.conf)](https://docs.clamav.net/manual/Usage/Configuration.html) — *Gap*: Documents directives without automated DoS-limit validation or 2026 CVE version gating.
- [Cisco Talos / ClamAV Security Advisories](https://blog.clamav.net/) — *Gap*: Publishes vulnerability notices without an offline CI SARIF linter for clamd.conf deployments.
- [CIS Linux Benchmark / Lynis Malware Scanner Checks](https://cisofy.com/lynis/) — *Gap*: Checks daemon presence rather than fine-grained clamd.conf byte-unit limits and TCPAddr bind hygiene.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + SARIF 2.1.0 CLI rc=2 (5 rules/5 results)
- **Review Summary**: Audited by R4 Security QA. V2 fixed inline comment/quote bypasses, K/M/G/raw-byte unit conversion (fixing raw-bytes-as-MB false positive), empty TCPAddr wildcard exposure, and closed file handles (0 ResourceWarnings).
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
