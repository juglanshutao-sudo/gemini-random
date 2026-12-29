# Deterministic PII & Secret Log Redactor CLI (`P07`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `C`
- **Entrypoint**: `pii_redact.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency log sanitizer detecting and redacting AWS keys, GitHub PATs, JWTs, Bearer tokens, emails, US SSNs, IPv4 addresses, and Luhn-verified credit cards with optional HMAC-SHA256 deterministic pseudonymization.

## Real-Demand Evidence
Engineering & support teams must scrub customer PII and Bearer/AWS credentials before sharing production logs or uploading crash traces to bug trackers and AI assistants.

## V2 → V3 Independent Review & Hardening
Reviewer B caught MAJOR missing BEARER_TOKEN pattern, overly greedy CREDIT_CARD regex merging adjacent numbers/trace IDs, and AWS key underscore boundary bug; all fixed in V3 with regression tests (2/2 tests PASS).

## References
- [OWASP Logging Cheat Sheet — Preventing Sensitive Data Exposure in Logs](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- [Microsoft Presidio — Context-Aware PII Detection & Anonymization](https://github.com/microsoft/presidio)
- [Gitleaks — Secret Scanning Rules & Regex Patterns](https://github.com/gitleaks/gitleaks)
