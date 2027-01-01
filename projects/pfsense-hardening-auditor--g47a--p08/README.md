# pfSense config.xml Offline Hardening Auditor (CVE-2026-92182 / ZDI-26-960)

- **Batch / Slot**: `20270101-g47a` / `P08`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R4 (c_1a4383a1ffcf55ca Security Auditors QA)

## Overview
Zero-dependency offline XML auditor for pfSense `config.xml` backups, targeting CVE-2026-92182 (`xmlrpc.php` LDAP/RADIUS auth bypass to Root RCE), WAN-exposed WebGUI/XMLRPC rules, HTTP WebGUI protocol, weak SSH auth (`sshdkeyonly`), and default admin exposure with SARIF 2.1.0 output.

## Publicly Verifiable Real-Demand Evidence
- https://pellera.com/blog/pfsense-authentication-bypass-cve-2026-92182-rce/

## Verified V2/V3 Highlights
- 5 rules (PFS-001..PFS-005) covering CVE-2026-92182 LDAP/RADIUS + XMLRPC sync exposure, WAN management port ranges, HTTP WebGUI, SSH password auth, and DNS rebind/HTTP referer checks.
- R4 P0 fix: rejects XML DOCTYPE/ENTITY declarations (XXE/billion-laughs defense), handles malformed XML gracefully, validates `<pfsense>` root, skips `<disabled/>` rules, parses port ranges, and flags `sshdkeyonly=both`.

## Reference Projects & Gap Analysis
- **[pfSense Config Backup Diff](https://docs.netgate.com/pfsense/en/latest/backup/index.html)** — Gap: Tracks configuration diffs only; performs no offline vulnerability or firewall-exposure analysis.
- **[Lynis (CISOfy)](https://github.com/CISOfy/lynis)** — Gap: Requires live host execution on FreeBSD/Linux; cannot audit exported `config.xml` files offline in CI.
- **[Nipper / Firewall Auditors](https://www.titania.com/)** — Gap: Commercial enterprise tooling; lacks lightweight zero-dependency SARIF auditing for CVE-2026-92182.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
