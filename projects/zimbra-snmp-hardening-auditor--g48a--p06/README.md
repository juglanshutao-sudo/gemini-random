# Zimbra ZCS localconfig.xml SNMP Hardening Auditor (CVE-2026-73570)

- **Batch / Slot**: `20270101-g48a` / `P06`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency offline XML auditor for Zimbra Collaboration Suite localconfig.xml detecting CVE-2026-73570 (ZCS < 10.1.20 with snmp_notify=true), external/spoofed snmp_trap_host, plaintext HTTP mail mode, weak LDAP passwords, and XXE DOCTYPE directives with SARIF 2.1.0 output.

## Key Verified V2 Highlights

- Maps ZCS-001..ZCS-005 directly to CVE-2026-73570 (CISA KEV Aug 2026) and Zimbra transport/credential hygiene.
- R4 V2 hardening: true ipaddress RFC1918/ULA/loopback validation (blocking '127.evil.com' spoofing & allowing '::1' while flagging TEST-NET/public IPs), duplicate <key> auditing, XML namespace handling, prerelease semver parsing, and comment-stripped DOCTYPE XXE checks.

## Public Real-Demand Evidence

- https://forcenet.jp/vuln/cve-2026-73570-zimbra-snmp/

## Reference Projects & Gap Analysis

- **[Nuclei Templates (Zimbra)](https://github.com/projectdiscovery/nuclei-templates)**: Active network probes requiring live target reachability; cannot perform offline pre-deployment localconfig.xml audits.
- **[Lynis](https://github.com/CISOfy/lynis)**: General Unix host hardening scanner without Zimbra localconfig.xml CVE-2026-73570 semantic parsing.
- **[Trivy](https://github.com/aquasecurity/trivy)**: Package/IaC scanner lacking Zimbra-specific XML key semantics (duplicate keys, snmp_notify + snmp_trap_host IP validation).

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R4 (Security Auditors QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
