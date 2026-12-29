# P08 — OAuth 2.0 + PKCE (RFC 7636) Flow Inspector & Redirect-URI Auditor

- **Project ID**: `oauth2-pkce-flow-inspector--gem9c4f--p08`
- **Batch**: `20261230-gem-9c4f` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Frontend and IAM engineers configuring SPA/mobile OAuth 2.0 flows frequently misconfigure PKCE S256, redirect_uri exact matching, query-parameter open redirects, and CSRF state/nonce guards; an offline inspector catches these before production.

## Overview
Offline OAuth 2.0 + PKCE (RFC 7636) simulator generating 43-char code_verifier and S256 SHA-256 code_challenge (WebCrypto + pure-JS SHA-256 fallback) with strict redirect_uri exact-match, loopback, userinfo, and percent-encoded traversal auditing.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer B flagged OAUTH005 ignoring query strings (?next=...) and userinfo, OAUTH003 missing IPv6 [::1] and allowing ftp://localhost, OAUTH006 missing %2e%2e traversal, and crypto.subtle failing on file:// origins.
- **V3 (Fixes & Regression)**: Enforced exact origin+pathname+search match and userinfo rejection, restricted non-HTTPS to http: on loopback (localhost/127.0.0.1/[::1]), added percent-decoded traversal checks, and embedded a pure-JS SHA-256 fallback; verified with node --check.

## Authoritative References
- [RFC 7636 — Proof Key for Code Exchange by OAuth Public Clients (PKCE)](https://datatracker.ietf.org/doc/html/rfc7636)
- [RFC 6749 — The OAuth 2.0 Authorization Framework](https://datatracker.ietf.org/doc/html/rfc6749)
- [RFC 9700 — Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
