# Cisco ASA / FTD Configuration Hardening Auditor (CVE-2026-131524)

- **Batch / Slot**: `20270101-g48a` / `P05`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency offline security auditor for Cisco ASA/FTD running-configs detecting CVE-2026-131524 vulnerable releases & exposed webvpn/IKEv2 client-services, broad Telnet/HTTP management access (including 0 0 and ::/0), and weak management posture, emitting JSON and SARIF 2.1.0.

## Key Verified V2 Highlights

- Detects CVE-2026-131524 vulnerable ASA 9.x / FTD 7.x-10.0.0 builds with active webvpn or IKEv2 client-services.
- R4 V2 hardening: indented webvpn block scoping (eliminating false positives on 'no enable outside' and global 'enable password'), 4-part ASA/FTD version parsing, and telnet 0 0 / ::/0 detection.
- Outputs machine-readable JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Public Real-Demand Evidence

- https://www.rapid7.com/blog/post/etr-cve-2026-131524-critical-rce-vulnerability-in-cisco-asa-and-ftd/
- https://dev.to/alexanderhollingsworth/cve-2026-131524-configuration-driven-exposure-inventory-for-asa-and-ftd-2hcj

## Reference Projects & Gap Analysis

- **[CiscoConfParse2](https://github.com/mpenning/ciscoconfparse2)**: General Cisco IOS/ASA config parser library; lacks built-in CVE-2026-131524 exposure rules and SARIF 2.1.0 CI output.
- **[Batfish](https://github.com/batfish/batfish)**: Heavy JVM network analysis platform requiring Docker/server setup rather than zero-dependency single-file offline CLI auditing.
- **[Nipper-ng](https://github.com/ironman-project/nipper-ng)**: Legacy C++ firewall auditor without 2026 KEV CVE-2026-131524 webvpn/IKEv2 client-services exposure detection.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R4 (Security Auditors QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
