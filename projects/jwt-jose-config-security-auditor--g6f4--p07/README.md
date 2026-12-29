# JWT & JOSE/JWKS Security Auditor CLI

- **Batch**: `20261230-g6f4` | **Slot**: `P07` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/jwt_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Offline static auditor for JWT tokens and JWKS bundles detecting alg=none, jku/x5u/x5c injection, weak RSA modulus bit-length, exposed EC/OKP/RSA-CRT private key fields, duplicate kids, and malformed claims.

## Core Mechanism
Defensive JSON/Base64URL parser with non-dict/unhashable kid/bool exp guards, exact int.bit_length() RSA modulus verification, x5c header check, and full EC/OKP/RSA-CRT private parameter leak scanner.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies non-dict JSON/unhashable kid/bool exp resilience, x5c header flagging, RSA-CRT & EC private key leak detection, and exact bit_length() checks.

## Verified Real-World Demand Evidence
- https://github.com/grafana/grafana/issues/109373
- https://github.com/backstage/backstage/issues/31513
- https://github.com/keycloak/keycloak/discussions/36824

## Verified References
- https://github.com/cerberauth/jwtop
- https://github.com/hahwul/jwt-hack
- https://github.com/nao1215/jose
- https://github.com/phish108/node-jose-tools
