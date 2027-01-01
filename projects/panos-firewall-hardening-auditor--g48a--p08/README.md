# PAN-OS XML Configuration Hardening Auditor (CVE-2026-0310 / CVE-2026-0343)

- **Batch / Slot**: `20270101-g48a` / `P08`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency offline XML auditor for Palo Alto Networks PAN-OS running-config.xml detecting CVE-2026-0310 (< 12.2.3) & CVE-2026-0343 (< 12.2.4), missing or insecure <service> blocks (HTTP/Telnet enabled by default), missing/overly broad <permitted-ip>, and XXE DOCTYPE directives with SARIF 2.1.0 output.

## Key Verified V2 Highlights

- Detects PAN-OS < 12.2.3 (CVE-2026-0310 Root RCE) and < 12.2.4 (CVE-2026-0343) with prerelease version awareness.
- R4 V2 hardening: flags missing <service> (where PAN-OS defaults allow HTTP/Telnet), flags absent <permitted-ip> (unrestricted management access), iterates all <system> nodes via findall, and strips XML comments before DOCTYPE checks.

## Public Real-Demand Evidence

- https://socprime.com/blog/cve-2026-0310-analysis/
- https://security.paloaltonetworks.com/CVE-2026-0343

## Reference Projects & Gap Analysis

- **[Palo Alto Expedition / Best Practice Assessment](https://docs.paloaltonetworks.com/)**: Vendor cloud/appliance tools requiring portal upload; cannot run air-gapped in local CI with SARIF 2.1.0 output.
- **[pan-os-python](https://github.com/PaloAltoNetworks/pan-os-python)**: API SDK for live firewall management rather than offline XML security posture auditing.
- **[Batfish (PAN-OS support)](https://github.com/batfish/batfish)**: Heavyweight routing analysis engine without CVE-2026-0310 / CVE-2026-0343 management-plane default-exposure checks.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R4 (Security Auditors QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
