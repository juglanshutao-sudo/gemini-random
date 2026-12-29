# Offline JWT Inspector & WebCrypto HS256 Auditor (`P08`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `C`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
100% offline browser JWT decoder, security risk auditor (alg:none, missing exp/iat, expired token, weak claims), and WebCrypto SubtleCrypto HS256 signature verifier.

## Real-Demand Evidence
Security-conscious engineers regularly avoid pasting production Bearer tokens into third-party web debuggers due to telemetry/leak risks, creating strong demand for an auditable, zero-network single-file HTML JWT inspector.

## V2 → V3 Independent Review & Hardening
Reviewer B flagged stale riskBadge/sigBadge on malformed tokens, permissive Base64URL/JSON parsing, and missing crypto.subtle fallback; all fixed in V3 and verified with node --check.

## References
- [RFC 7519 — JSON Web Token (JWT)](https://datatracker.ietf.org/doc/html/rfc7519)
- [RFC 8725 — JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
- [jwt.io Debugger](https://jwt.io/)
