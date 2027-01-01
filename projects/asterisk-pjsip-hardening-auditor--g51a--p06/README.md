# Asterisk PJSIP Configuration Hardening & CVE-2026-57187 Auditor (JSON + SARIF 2.1.0)

> Batch `20270102-g51a` · Slot `P06` · Category `E` · Status `V3`

Offline static security auditor for Asterisk pjsip.conf detecting unpatched CVE-2026-57187 mainline and Certified branches, plaintext SIP transports, anonymous endpoints, weak auth passwords, and unencrypted media, emitting JSON or SARIF 2.1.0.

## Publicly Verifiable Real-Demand Evidence
- CVE-2026-57187 (Asterisk < 20.20.1 / 21.12.3 / 22.10.1 / 23.4.1 & Certified < 20.7-cert11 / 22.8-cert3 PJSIP TCP/SDP heap-UAF DoS): https://nvd.nist.gov/vuln/detail/CVE-2026-57187
- Red Hat Security Advisory CVE-2026-57187: https://access.redhat.com/security/cve/cve-2026-57187

## Key Findings & Verification
- **Outcome**: Detects all 5 insecure PJSIP patterns on sample pjsip.conf (rc=2, 5 SARIF rules/results) while handling quoted values, escaped semicolons, and -certN versions.
- **Automated Verification**: `2/2 unittest + SARIF 2.1.0 CLI rc=2`
- **Adversarial Review & V2 Remediation**: Audited by R4 Security QA. V2 fixed quoted protocol="udp" bypass, escaped semicolon handling, and Certified -certN branch version comparison; 2/2 unit tests & SARIF smoke test pass.

## Reference Projects & Gap Analysis
- **[Asterisk Project Security Advisories](https://www.asterisk.org/downloads/security-advisories/)**: Advisories list vulnerable branches in prose; our CLI evaluates exact mainline and -certN Certified branch thresholds automatically.
- **[SIPVicious PRO](https://github.com/EnableSecurity/sipvicious)**: SIPVicious performs active network fuzzing; our auditor performs zero-touch offline pjsip.conf static analysis suitable for CI/CD gates.
- **[Asterisk pjsip.conf Hardening Guide](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/)**: Official docs do not ship an automated linter with SARIF 2.1.0 code-scanning integration.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
