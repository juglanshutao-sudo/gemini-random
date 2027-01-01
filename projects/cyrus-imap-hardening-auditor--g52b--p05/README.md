# Cyrus IMAPd Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

**Batch**: `20270102-g52b` | **Slot**: `P05` | **Category**: `E` | **Status**: `V3`

## Overview
Offline static security auditor for Cyrus IMAPd imapd.conf files detecting unpatched CVE-2026-47087 (XFER memory corruption) and CVE-2026-61910 (Sieveshell heap OOB) versions, plaintext login without TLS, disabled TLS certs, legacy SSL/TLSv1.0-1.1 protocols, and anonymous SASL mechanisms, with JSON and SARIF 2.1.0 output.

## Key Result
Detects all 6 high/critical misconfigurations on sample imapd.conf (exit code 2, 6 SARIF rules/6 results) and passes hardened Cyrus IMAP configs with 0 false positives.

## Public 2026 CVE Evidence
- CVE-2026-47087 (Cyrus IMAPd XFER memory corruption): https://www.cve.org/CVERecord?id=CVE-2026-47087
- CVE-2026-61910 (Cyrus IMAPd Sieveshell heap out-of-bounds): https://www.sentinelone.com/vulnerability-database/cve-2026-61910/

## Reference Projects & Gap Analysis
- [Cyrus IMAP Official Documentation (imapd.conf)](https://www.cyrusimap.org/imap/reference/manpages/configs/imapd.conf.html) — *Gap*: Reference manual lists directives without automated CVE version gating or CI-ready SARIF security checks.
- [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/) — *Gap*: Covers generic TLS ciphers but does not audit Cyrus-specific SASL plaintext, XFER/Sieve CVE versions, or imapd.conf last-wins overrides.
- [Lynis Mail & Messaging Security Audit](https://cisofy.com/lynis/) — *Gap*: Performs coarse host checks without static offline imapd.conf parsing or 2026 Cyrus CVE coverage.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + SARIF 2.1.0 CLI rc=2 (6 rules/6 results)
- **Review Summary**: Audited by R4 Security QA. V2 fixed 3.9.x/3.11.x version range gaps, inline # comment stripping, quoted value normalization, tls_server_cert: disabled detection, tls1/ssl2 coverage, last-wins directive override semantics, and closed file handles (0 ResourceWarnings).
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
