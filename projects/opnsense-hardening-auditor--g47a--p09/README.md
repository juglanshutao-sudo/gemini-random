# OPNsense config.xml Offline Hardening Auditor (CVE-2026-58391 & CVE-2026-119423)

- **Batch / Slot**: `20270101-g47a` / `P09`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R4 (c_1a4383a1ffcf55ca Security Auditors QA)

## Overview
Zero-dependency offline XML auditor for OPNsense `config.xml` backups, targeting CVE-2026-58391 (stored XSS in alias/category descriptions `< 26.1.11`), CVE-2026-119423 (core log injection `< 26.7.8`), HTTP WebGUI, root/password SSH login, and insecure syslog/remote-access settings with SARIF 2.1.0 output.

## Publicly Verifiable Real-Demand Evidence
- https://www.cve.org/CVERecord?id=CVE-2026-119423
- https://www.sentinelone.com/vulnerability-database/cve-2026-58391/

## Verified V2/V3 Highlights
- 5 rules (OPN-001..OPN-005) auditing firmware version floors (26.1.11 / 26.7.8), stored XSS vectors in alias/category descriptions, HTTP WebGUI, SSH root/password auth, and WAN management exposure.
- R4 P0 fix: blocks XML DOCTYPE/ENTITY (XXE defense), handles malformed XML gracefully, eliminates benign-quote false positives in `OPN-002`, handles self-closing `<enabled/>` tags, and parses prerelease firmware tags.

## Reference Projects & Gap Analysis
- **[OPNsense Security Audit Tool (`opnsense-audit`)](https://docs.opnsense.org/manual/firmware.html)** — Gap: Runs live `pkg audit` on the firewall appliance; cannot scan offline `config.xml` backups for stored XSS payloads or SSH/WebGUI misconfigurations.
- **[OpenSCAP](https://www.open-scap.org/)** — Gap: Targets RHEL/Debian/OVAL host profiles without native OPNsense `config.xml` semantic rules.
- **[Semgrep XML Rules](https://semgrep.dev/)** — Gap: Generic pattern matching without OPNsense firmware semver range logic or dual-CVE SARIF mapping.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
