# Dropbear SSH Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

**Batch**: `20270102-g52b` | **Slot**: `P06` | **Category**: `E` | **Status**: `V3`

## Overview
Offline static security auditor for Dropbear SSH config/init files detecting unpatched CVE-2026-146431 and CVE-2026-159628 versions, bundled/standalone password auth (-s/-g) and remote port forwarding (-a/-j/-k) risks, wildcard bind addresses (-p 22 / *:22 / :::22), and root login exposure, emitting JSON or SARIF 2.1.0.

## Key Result
Detects all 6 Dropbear hardening and CVE findings on sample config (exit code 2, 6 SARIF rules/6 results) with zero false positives on hardened configs including banner comments.

## Public 2026 CVE Evidence
- CVE-2026-146431 (Dropbear SSH vulnerability): https://access.redhat.com/security/cve/CVE-2026-146431
- CVE-2026-159628 (Dropbear SSH vulnerability): https://nvd.nist.gov/vuln/detail/CVE-2026-159628

## Reference Projects & Gap Analysis
- [Dropbear SSH Official Repository & Manual](https://matt.ucc.asn.au/dropbear/dropbear.html) — *Gap*: Documents CLI flags without automated embedded-Linux/OpenWrt config linting or 2026 CVE checks.
- [ssh-audit](https://github.com/jtesta/ssh-audit) — *Gap*: Requires a live network SSH daemon; our tool statically audits Dropbear init/OpenWrt configs offline in CI with SARIF 2.1.0.
- [OpenWrt Dropbear Security Hardening Guide](https://openwrt.org/docs/guide-user/base-system/dropbear) — *Gap*: Provides manual checklist guidance rather than deterministic bundled-flag and wildcard-bind static auditing.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + SARIF 2.1.0 CLI rc=2 (6 rules/6 results)
- **Review Summary**: Audited by R4 Security QA. V2 fixed bundled short-flag parsing (-sa/-aw), quoted PasswordAuth="yes", wildcard port specs (-p 22/*:22/:::22), inline comment false positives on banners/-r -a, and closed file handles (0 ResourceWarnings).
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
