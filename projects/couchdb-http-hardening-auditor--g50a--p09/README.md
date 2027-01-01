# Apache CouchDB local.ini Hardening Auditor (CVE-2026-147205 / 147198 / 147197)

- **Batch**: `20270101-g50a` | **Slot**: `P09` | **Category**: `E` | **Track**: `real_demand` | **Stage**: `V3`

## Overview

Offline static auditor for Apache CouchDB `local.ini` detecting unpatched <=3.5.3 releases (CVE-2026-147205 gzip 4 GB bomb, CVE-2026-147198 admin OS RCE, CVE-2026-147197 replication SSRF), wildcard bind, unauthenticated access, `infinity` request limits, and malformed admin hashes with SARIF 2.1.0 output.

## Real-Demand Evidence (Publicly Verifiable 2026 CVEs)

- [CVE-2026-147205 (Apache CouchDB gzip 4 GB bomb DoS)](https://www.cve.org/CVERecord?id=CVE-2026-147205)
- [Apache Security Advisories 2026-12-22 (CVE-2026-147198 / CVE-2026-147197)](https://feedly.com/cve/security-advisories/apache/2026-12-22-apache-security-advisories-2026-12-22)

## Reference Projects & Gap Analysis

- [Apache CouchDB Configuration Reference](https://docs.couchdb.org/en/stable/config/http.html): Official HTTP config reference; lacks automated offline hardening linter.
- [Fauxton Web Admin](https://couchdb.apache.org/fauxton-visual-guide/): Live admin dashboard; does not perform static CI SARIF scanning of `local.ini`.
- [InSpec / Chef Compliance](https://github.com/inspec/inspec): Runtime host auditing DSL; requires live instance access unlike our zero-dependency static INI auditor.

## Key Verification & Empirical Findings (V2 -> V3)

Detects 5/5 insecure findings (`rc=2`, 5 SARIF rules) on vulnerable `local.ini` samples and 0 findings on hardened configs, including V2 rejection of bare `-pbkdf2-` spoofed hashes, `max_http_request_size = infinity`, and `[chttpd_auth] require_valid_user` recognition.

## Independent Adversarial Review & V2 Remediation Summary

- R4 (Security Auditors QA): Found P0 bare `-pbkdf2-` bypass and P1 `max_http_request_size = infinity` FN & `[chttpd_auth] require_valid_user` FP. Remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 src/auditor.py examples/insecure_local.ini --format sarif
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
