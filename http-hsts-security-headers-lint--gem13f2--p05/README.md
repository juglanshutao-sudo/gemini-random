# Zero-Dependency HTTP Security Headers & HSTS Policy Auditor

- **Project ID**: `http-hsts-security-headers-lint--gem13f2--p05`
- **Batch**: `20261230-gem-13f2` (`P05`)
- **Category**: `C` — 工程审计与开发工具
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Offline Python CLI auditing raw HTTP response headers or JSON maps against 8 OWASP Secure Headers & RFC 6797 rules (HSTS max-age=0/preload, nosniff, CSP frame-ancestors value check, Referrer-Policy last-token fallback, Permissions-Policy, COOP, stack leaks, and CORP/COEP).

## Real-Demand Evidence

DevSecOps and web-platform teams routinely gate CI/CD staging deployments on HTTP response header baselines (HSTS, CSP frame-ancestors, COOP/CORP) and need a deterministic offline CLI linter that works on captured response dumps without external scanners.

## How to Run

```bash
python3 headers_audit.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `headers_audit.py` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Audited all HSTS headers with word-boundary max-age (explicitly flagging max-age=0), parsed actual CSP frame-ancestors values to reject */http:/https:, applied browser last-recognized-token semantics to Referrer-Policy, added CORP/COEP rule HDR-008, and stripped JSON list values.

## References

- [RFC 6797 — HTTP Strict Transport Security (HSTS)](https://datatracker.ietf.org/doc/html/rfc6797)
- [OWASP Secure Headers Project](https://owasp.org/www-project-secure-headers/)
- [W3C Content Security Policy Level 3 — frame-ancestors](https://www.w3.org/TR/CSP3/#directive-frame-ancestors)
