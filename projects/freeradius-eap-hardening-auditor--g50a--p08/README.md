# FreeRADIUS EAP & clients.conf Hardening Auditor (CVE-2026-127029 / 127030)

- **Batch**: `20270101-g50a` | **Slot**: `P08` | **Category**: `E` | **Track**: `real_demand` | **Stage**: `V3`

## Overview

Offline static auditor for FreeRADIUS `mods-enabled/eap` and `clients.conf` detecting CVE-2026-127029 (`eap-sim` stack buffer overflow), CVE-2026-127030 (`eap-fast` session ticket overflow), wildcard client subnets, and weak shared secrets with SARIF 2.1.0 output.

## Real-Demand Evidence (Publicly Verifiable 2026 CVEs)

- [CVE-2026-127029 (FreeRADIUS eap-sim unbounded identity stack buffer overflow)](https://www.cve.org/CVERecord?id=CVE-2026-127029)
- [Red Hat CVE-2026-127030 (FreeRADIUS eap-fast session ticket stack buffer overflow)](https://access.redhat.com/security/cve/cve-2026-127030)

## Reference Projects & Gap Analysis

- [FreeRADIUS Security Advisories](https://freeradius.org/security/): Upstream advisories; no standalone static config linter with SARIF output.
- [radtest / eapol_test](https://w1.fi/wpa_supplicant/): Active RADIUS/EAP authentication test clients; require a running server rather than static CI config gating.
- [OpenSCAP](https://www.open-scap.org/): OS compliance scanner; lacks FreeRADIUS 2026 EAP-SIM/EAP-FAST block & single-line client secret rules.

## Key Verification & Empirical Findings (V2 -> V3)

Detects 5/5 insecure findings (`rc=2`, 5 SARIF rules) on vulnerable FreeRADIUS configs and 0 findings on hardened configs, including V2 detection of quoted `default_eap_type`, multiline `sim\n{` / `fast\n{` blocks, and single-line `client` blocks.

## Independent Adversarial Review & V2 Remediation Summary

- R4 (Security Auditors QA): Found P0 false negatives on quoted `default_eap_type`, multiline `sim`/`fast` blocks, and single-line `client` blocks. Remediated and unit-tested in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 src/auditor.py examples/insecure_eap.conf --format sarif
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
