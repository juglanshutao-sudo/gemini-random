# PowerDNS Authoritative Hardening Auditor (SA-2026-14: CVE-2026-123757..124727)

- **Batch**: `20270101-g50a` | **Slot**: `P06` | **Category**: `E` | **Track**: `real_demand` | **Stage**: `V3`

## Overview

Offline static auditor for PowerDNS Authoritative `pdns.conf` detecting unpatched SA-2026-14 releases (<=4.9.18 / <=5.0.8 / <=5.1.5), open AXFR/API exposure, weak API keys, and missing `webserver-allow-from` with JSON and SARIF 2.1.0 output.

## Real-Demand Evidence (Publicly Verifiable 2026 CVEs)

- [PowerDNS Security Advisory 2026-14 (CVE-2026-123757 / 123758 / 123764 / 124727)](https://doc.powerdns.com/authoritative/security-advisories/powerdns-advisory-2026-14.html)

## Reference Projects & Gap Analysis

- [PowerDNS Official Security Advisories](https://doc.powerdns.com/authoritative/security-advisories/): Advisory documentation without automated config linting.
- [dnsviz](https://dnsviz.net/): External live DNSSEC diagnostic; cannot audit internal `pdns.conf` API/webserver/AXFR policies pre-deployment.
- [Checkov](https://www.checkov.io/): IaC static analyzer; does not include PowerDNS `pdns.conf` `+=` directive parsing or SA-2026-14 version gating.

## Key Verification & Empirical Findings (V2 -> V3)

Detects 5/5 insecure findings (`rc=2`, 5 SARIF rules) on vulnerable `pdns.conf` samples and 0 findings on hardened configs, including V2 handling of PowerDNS `+=` append syntax and exact `/0` CIDR matching without `10.0.0.0/0` false positives.

## Independent Adversarial Review & V2 Remediation Summary

- R4 (Security Auditors QA): Found P0 `+=` append syntax bypass and P1 CIDR substring FP (`10.0.0.0/0`), plus shared version/IPv6/SARIF rules fixes. All remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 src/auditor.py examples/insecure_pdns.conf --format sarif
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
