# P05 · Zero-Dependency X.509 PEM Certificate & ASN.1 DER Security Auditor

- **Project ID**: `x509-pem-cert-chain-lint--gem12e7--p05`
- **Batch**: `20261230-gem-12e7` | **Category**: `C (工程审计与开发工具)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `cert_audit.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: DevOps/SRE teams and air-gapped CI pipelines routinely face silent TLS outages from SHA-1 signatures, <2048-bit RSA keys, missing SANs (RFC 5280 / CA/B Forum), weak EC curves, or near-expiry certificates without wanting OpenSSL binary dependencies.

## Overview
Pure-Python ASN.1 DER & PEM X.509 v3 certificate security linter auditing signature algorithms (SHA-1/MD5), exact RSA modulus bit-length (<2048-bit), EC curves, strict UTC/GeneralizedTime expiry windows, SAN presence, CA basicConstraints criticality, and TBS/outer signature OID consistency.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `cert_audit.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Replaced approximate byte-length key check with exact int.from_bytes(modulus,'big').bit_length() (catches 2047-bit RSA); added strict UTCTime/GeneralizedTime regex + timezone parsing, CA basicConstraints critical check (X509-007), EC curve OID validation, OID arc-2 decode fix, TBS vs outer signature OID verification, and strict base64 validation.

## Authoritative References
- [RFC 5280 — Internet X.509 Public Key Infrastructure Certificate and CRL Profile](https://datatracker.ietf.org/doc/html/rfc5280)
- [CA/Browser Forum — Baseline Requirements for TLS Server Certificates](https://cabforum.org/working-groups/server/baseline-requirements/requirements/)
- [zlint — X.509 Certificate Linter (ZMap Project)](https://github.com/zmap/zlint)
