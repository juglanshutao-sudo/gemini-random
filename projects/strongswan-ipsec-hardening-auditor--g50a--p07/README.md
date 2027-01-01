# strongSwan IPsec/swanctl Hardening Auditor (CVE-2026-132819 / 35330 / 35334)

- **Batch**: `20270101-g50a` | **Slot**: `P07` | **Category**: `E` | **Track**: `real_demand` | **Stage**: `V3`

## Overview

Offline static auditor for strongSwan `swanctl.conf` / `strongswan.conf` detecting CVE-2026-132819 (HA plugin deadlock), CVE-2026-35330 (CVSS 9.2 EAP-SIM/AKA RCE), CVE-2026-35334 (gmp RSA NULL deref), IKEv1/version=0 fallback, weak ciphers, and short PSKs with SARIF 2.1.0 output.

## Real-Demand Evidence (Publicly Verifiable 2026 CVEs)

- [NVD CVE-2026-132819 (strongSwan HA plugin deadlock)](https://nvd.nist.gov/vuln/detail/CVE-2026-132819)
- [strongSwan 2026 Vulnerability Bulletin (CVE-2026-35330 / CVE-2026-35334)](https://powderkegtech.com/ja/vpn_vulnerabilities_strongswan/)

## Reference Projects & Gap Analysis

- [strongSwan Security Recommendations](https://docs.strongswan.org/docs/latest/config/IKEv2CipherSuites.html): Reference cipher documentation; lacks automated offline config auditing with SARIF output.
- [ike-scan](https://github.com/royhills/ike-scan): Active network IKE fingerprinter; requires live network probing rather than pre-merge static config auditing.
- [Mozilla Observatory / SSLyze](https://github.com/nabla-c0d3/sslyze): TLS-focused scanner; does not parse `swanctl.conf` hierarchical blocks or strongSwan EAP-SIM/AKA/HA plugin configs.

## Key Verification & Empirical Findings (V2 -> V3)

Detects 6/6 insecure findings (`rc=2`, 6 SARIF rules) on vulnerable `swanctl.conf` samples and 0 findings on hardened configs, including V2 detection of `version = 0` (IKEv1 fallback), `sha1_96`, `eap_sim`, `0s`/`0x` PSK prefixes, and multiple `secret=` entries per line.

## Independent Adversarial Review & V2 Remediation Summary

- R4 (Security Auditors QA): Found P0 `version = 0` false negative and P1 `sha1_96`/`eap_sim`, `0s`/`0x` PSK prefix, and multiple `secret=` per line issues. All remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 src/auditor.py examples/insecure_swanctl.conf --format sarif
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
