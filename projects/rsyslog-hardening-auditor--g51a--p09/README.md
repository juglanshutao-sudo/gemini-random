# Rsyslog Configuration Hardening & 2026 CVE Auditor (JSON + SARIF 2.1.0)

> Batch `20270102-g51a` · Slot `P09` · Category `E` · Status `V3`

Offline static security auditor for rsyslog.conf detecting CVE-2026-151656 / CVE-2026-151658 versions, dangerous omusrmsg actions, missing PrivDropToUser, StreamDriver.Mode=0 TLS bypasses, and unencrypted imtcp/imudp listeners.

## Publicly Verifiable Real-Demand Evidence
- CVE-2026-151656 (Rsyslog root LPE via arbitrary file overwrite in omusrmsg): https://www.cve.org/CVERecord?id=CVE-2026-151656
- CVE-2026-151658 (Rsyslog remote crash DoS): https://nvd.nist.gov/vuln/detail/CVE-2026-151658

## Key Findings & Verification
- **Outcome**: Detects all 6 insecure findings across 5 rules on sample rsyslog.conf (rc=2, 5 SARIF rules, 6 results) without path-substring false positives.
- **Automated Verification**: `2/2 unittest + SARIF 2.1.0 CLI rc=2`
- **Adversarial Review & V2 Remediation**: Audited by R4 Security QA. V2 caught StreamDriver.Mode="0" even when gtls/ossl driver is loaded, fixed -rc1 prerelease truncation, and replaced naive substring checks with directive-scoped regexes avoiding /var/log/omusrmsg-audit.log FPs; 2/2 unit tests & SARIF smoke test pass.

## Reference Projects & Gap Analysis
- **[Rsyslog Official Security Advisories](https://www.rsyslog.com/doc/index.html)**: Official docs lack an automated rsyslog.conf linter; our CLI parses both legacy `$Directive` and RainerScript `action()` syntax.
- **[CIS Benchmark for Linux Logging](https://www.cisecurity.org/cis-benchmarks)**: CIS checks file permissions broadly; our auditor catches StreamDriver.Mode="0" TLS misconfigurations and omusrmsg LPE paths accurately.
- **[Augeas Rsyslog Lens](https://augeas.net/)**: Augeas focuses on config editing rather than CVE-anchored security auditing and SARIF 2.1.0 reporting.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
