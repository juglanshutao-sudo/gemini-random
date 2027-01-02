# Offline X.509 PEM Certificate Chain & Expiry Auditor CLI

- **Batch**: `20261230-g7h5` | **Slot**: `P09` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/x509_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Offline multi-certificate PEM chain auditor checking expiry windows, weak RSA key sizes, SHA-1/MD5 signatures, missing leaf SANs, intermediate CA:TRUE constraints, and broken chain ordering.

## Core Mechanism
LC_ALL=C OpenSSL inspection parsing Public Key Algorithm explicitly (avoiding ECDSA CN false positives), per-cert malformed PEM error isolation (TLS009), and intermediate Basic Constraints checks.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies RSA-1024 + 5-day expiry + missing SAN detection, zero TLS005 false positive on ECDSA P-256 cert with 'rsa.example.com' CN, and structured TLS009 on corrupt PEM.

## Verified Real-World Demand Evidence
- https://github.com/enix/x509-certificate-exporter/issues/512
- https://github.com/enix/x509-certificate-exporter/issues/371
- https://github.com/smallstep/cli/issues/1162

## Verified References
- https://github.com/square/certigo
- https://github.com/smallstep/cli
- https://github.com/enix/x509-certificate-exporter
- https://github.com/sriharifortitude/certwarden
- https://github.com/ranxiang116-cmyk/certlens
