# Offline DNS Zone SPF / DMARC / DKIM Security Auditor CLI (`P06`)

- **Project ID**: `dns-zone-spf-dmarc-lint--gem10a8--p06`
- **Batch**: `20261230-gem-10a8` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `dns_email_lint.py`
- **Independent Reviews**: `1`
## Overview
Zero-dependency offline CLI auditing BIND/DNS TXT zone files for RFC 7208 SPF 10-lookup limits & +all, RFC 7489 DMARC enforcement/pct/duplicates, and RFC 6376 DKIM RSA/Ed25519 key hygiene.

## Real-World Demand Evidence
Google and Yahoo's 2024+ bulk-sender enforcement made SPF (>10 DNS lookup PermError), DMARC enforcement, and DKIM key hygiene a mandatory pre-deploy check for DNS zone GitOps repos.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 parser fixes: added multi-string quoted TXT concatenation & parenthesized multi-line unfolding, per-owner SPF duplicate tracking, case-insensitive DKIM tag parsing, and Ed25519 key-length exemption.

## Authoritative References
- [RFC 7208 — Sender Policy Framework (SPF) for Authorizing Use of Domains in Email](https://datatracker.ietf.org/doc/html/rfc7208)
- [RFC 7489 — Domain-based Message Authentication, Reporting, and Conformance (DMARC)](https://datatracker.ietf.org/doc/html/rfc7489)
- [RFC 6376 — DomainKeys Identified Mail (DKIM) Signatures](https://datatracker.ietf.org/doc/html/rfc6376)
