# Dnsmasq Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

**Batch**: `20270102-g52b` | **Slot**: `P08` | **Category**: `E` | **Status**: `V3`

## Overview
Offline static security auditor for dnsmasq.conf files detecting unpatched CVE-2026-2291 / 4890-4893 / 5172 / 149676 versions, exposed wildcard listen-address bindings, open DNS recursion without bind-interfaces, insecure TFTP without tftp-secure, and disabled DNSSEC/rebind protection, emitting JSON or SARIF 2.1.0.

## Key Result
Detects all 6 insecure dnsmasq directives and 2026 CVE risks on sample config (exit code 2, 6 SARIF rules/6 results) and eliminates false positives on hardened configs.

## Public 2026 CVE Evidence
- CVE-2026-2291 / 4890-4893 / 5172 (Dnsmasq JVN Advisory): https://jvn.jp/vu/JVNVU90845089/
- CVE-2026-149676 (Dnsmasq vulnerability): https://nvd.nist.gov/vuln/detail/CVE-2026-149676

## Reference Projects & Gap Analysis
- [Dnsmasq Official Manpage & Changelog](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html) — *Gap*: Documents configuration syntax without automated static CVE auditing or SARIF CI integration.
- [JVN Vulnerability Notes (JVNVU#90845089)](https://jvn.jp/vu/JVNVU90845089/) — *Gap*: Publishes 2026 Dnsmasq vulnerability advisories without an automated config-hardening linter.
- [DNSSEC / Open Resolver Project Checklists](https://openresolverproject.org/) — *Gap*: Tests live resolvers over the network rather than auditing dnsmasq.conf files statically before deployment.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + SARIF 2.1.0 CLI rc=2 (6 rules/6 results)
- **Review Summary**: Audited by R4 Security QA. V2 fixed naive 'rel2' substring version bug (2.91rel2 bypass & 2.92rel10 FP), comma-separated listen-address parsing, inline comment stripping, enable-tftp=false FP, and closed file handles (0 ResourceWarnings).
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
