# Offline HTTP Set-Cookie Security & RFC 6265bis Prefix Auditor (`P08`)

- **Project ID**: `http-cookie-samesite-auditor--gem10a8--p08`
- **Batch**: `20261230-gem-10a8` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html`
- **Independent Reviews**: `1`
## Overview
100% client-side offline auditor validating Set-Cookie headers against RFC 6265bis (__Host-/__Secure- prefixes, 400-day Max-Age/Expires cap, CHIPS Partitioned, duplicate attributes, and session HttpOnly rules).

## Real-World Demand Evidence
Misconfigured Set-Cookie headers (missing Secure/HttpOnly, broken __Host- prefixes, SameSite=None without Secure, or >400-day Max-Age) are recurring OWASP ASVS V3.4 findings that developers prefer auditing offline without pasting tokens into web tools.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 hardening: fixed __Host- bypass when empty Domain= is present, added duplicate-attribute (CK008), nameless-cookie (CK009), invalid Max-Age/Expires (CK010), and Partitioned (CK011) checks.

## Authoritative References
- [IETF RFC 6265bis — Cookies: HTTP State Management Mechanism](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis)
- [OWASP ASVS v4.0 — Section 3.4 Cookie-based Session Management](https://owasp.org/www-project-application-security-verification-standard/)
- [MDN Web Docs — Using HTTP Cookies & Cookie Prefixes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies)
