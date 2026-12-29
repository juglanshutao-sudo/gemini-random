# P05 — Offline TLS/SSL Nginx, Apache & HAProxy Cipher Policy Auditor CLI

- **Project ID**: `tls-cipher-policy-auditor--gem9c4f--p05`
- **Batch**: `20261230-gem-9c4f` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `tls_audit.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: DevOps/SRE teams routinely audit Nginx, Apache, and HAProxy TLS configs in air-gapped CI pipelines against Mozilla Modern/Intermediate guidelines to block TLS 1.0/1.1, RC4/3DES/CBC ciphers, missing PFS, and weak HSTS.

## Overview
Zero-dependency offline TLS policy auditor parsing Nginx, Apache, and HAProxy directives for deprecated protocols (SSLv2–TLSv1.1 / SSLProtocol all), weak/CBC/meta-group ciphers, missing PFS, session tickets, and HSTS max-age.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer B flagged missing HAProxy directives, Apache 'SSLProtocol all' bypass, uncaught CBC -SHA256/-SHA384 and OpenSSL meta-groups (ALL/HIGH/DEFAULT), bare 'ssl_ciphers;' IndexError, and mixed-quote comment stripping.
- **V3 (Fixes & Regression)**: Added HAProxy directive support, Apache 'all' negation verification, CBC/meta-group detection, bare-directive guard, and separate single/double quote tracking; self-test 4/4 PASS.

## Authoritative References
- [Mozilla Server Side TLS Configuration Guidelines (v5.7)](https://wiki.mozilla.org/Security/Server_Side_TLS)
- [RFC 8996 — Deprecating TLS 1.0 and TLS 1.1](https://datatracker.ietf.org/doc/html/rfc8996)
- [RFC 6797 — HTTP Strict Transport Security (HSTS)](https://datatracker.ietf.org/doc/html/rfc6797)
