# JWKS (/.well-known/jwks.json) Keyset & Cryptographic Hygiene Auditor

- **Project ID**: `jwt-jwks-keyset-rotation-lint--gem14a9--p07`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P07` | **Category**: `C (工程审计与开发工具)`
- **Entrypoint**: `jwks_audit.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Zero-dependency Python CLI auditing JWKS JSON documents against RFC 7517/7518/8037/8725 (JWK-001..JWK-006): private/oct key leak detection, RSA modulus (>= 2048b) and public exponent (odd e >= 65537), EC & OKP curve hygiene, non-blank unique kid, case-insensitive unsafe alg blocking, and alg/kty/curve compatibility checks.

## Real-Demand Evidence

Identity and API platform teams publishing OIDC /.well-known/jwks.json endpoints must prevent catastrophic private-key leaks (d/p/q/k), weak RSA keys, duplicate kid rotation outages, and algorithm-confusion misconfigurations in CI.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `jwks_audit.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Added OKP curve validation (Ed25519/Ed448/X25519/X448), RSA public exponent e >= 65537 odd check, case-insensitive unsafe alg detection, alg/kty/EC-curve compatibility checks, whitespace-only kid rejection, and non-dict JSON root guard.

## Authoritative References

- [RFC 7517 — JSON Web Key (JWK)](https://datatracker.ietf.org/doc/html/rfc7517)
- [RFC 8037 — CFRG Elliptic Curve Diffie-Hellman (ECDH) and Signatures in JOSE (OKP)](https://datatracker.ietf.org/doc/html/rfc8037)
- [RFC 8725 — JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
