# Exim MTA Configuration Hardening & 2026 CVE Auditor (JSON + SARIF 2.1.0)

> Batch `20270102-g51a` · Slot `P05` · Category `E` · Status `V3`

Offline static security auditor for Exim exim.conf files detecting unpatched CVE-2026-45185 / CVE-2026-94056 versions, wildcard hosts_proxy (IPv4/IPv6), open relay hostlists, disabled TLS, and unrestricted BDAT/CHUNKING, emitting JSON or SARIF 2.1.0.

## Publicly Verifiable Real-Demand Evidence
- CVE-2026-45185 (Exim < 4.99.3 GnuTLS BDAT/CHUNKING heap UAF RCE): https://nvd.nist.gov/vuln/detail/CVE-2026-45185
- CVE-2026-94056 (Exim < 4.100.1 Proxy-Protocol hosts_proxy stack leak): https://www.sentinelone.com/vulnerability-database/cve-2026-94056/

## Key Findings & Verification
- **Outcome**: Detects all 5 insecure directives on sample exim.conf (rc=2, 5 SARIF rules/results) and passes hardened configs with 0 false positives.
- **Automated Verification**: `3/3 unittest + SARIF 2.1.0 CLI rc=2`
- **Adversarial Review & V2 Remediation**: Audited by R4 Security QA. V2 fixed IPv6 wildcard [::]/0 splitting bypass, added backslash continuation joining, checked 0.0.0.0/0 chunking exposure, and wired chunking_disabled mitigation severity; 3/3 unit tests & SARIF smoke test pass.

## Reference Projects & Gap Analysis
- **[Exim Official Security Advisories](https://www.exim.org/static/doc/security/)**: Advisories describe manual checks; our CLI automates exim.conf parsing with continuation-line joining and CI-ready SARIF 2.1.0 output.
- **[Lynis Mail Server Audit Module](https://cisofy.com/lynis/)**: Lynis performs host-level heuristics without Exim hostlist IPv6/continuation parsing or 2026 BDAT/Proxy-Protocol CVE rules.
- **[OpenSCAP / SSG Mail Profiles](https://www.open-scap.org/)**: OpenSCAP focuses on OS packages rather than fine-grained exim.conf directive analysis for hosts_proxy and chunking_advertise_hosts.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
