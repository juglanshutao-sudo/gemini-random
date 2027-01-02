# BIND 9 named.conf Hardening Auditor (CVE-2026-80274 / CVE-2026-3593 / CVE-2026-13321)

- **Batch / Slot**: `20270101-g48a` / `P09`
- **Category**: `E` | **Exploration**: `False` | **Real-Demand**: `True`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Zero-dependency offline auditor for BIND 9 named.conf detecting 2026 DoS/UAF releases (< 9.20.29 / 9.20.26 / 9.20.23), multiline & ACL-aliased open allow-recursion / allow-transfer blocks, negated !any exclusions, unhardened DoH http blocks, and exposed version disclosures with SARIF 2.1.0 output.

## Key Verified V2 Highlights

- Covers CVE-2026-80274 (< 9.20.29), CVE-2026-13321 (< 9.20.26), and CVE-2026-3593 (< 9.20.23) with prerelease parsing.
- R4 V2 hardening: full-file comment stripping (C/C++/shell comments), multiline allow-recursion/allow-transfer block parsing, recursive acl indirection resolution, and !any negation filtering.

## Public Real-Demand Evidence

- https://jprs.jp/tech/security/2026-09-17-bind9-vuln-unsignednsec.html
- https://jvn.jp/vu/JVNVU99225456/
- https://jprs.jp/tech/security/2026-07-23-bind9-vuln-nsec.html

## Reference Projects & Gap Analysis

- **[ISC named-checkconf](https://gitlab.isc.org/isc-projects/bind9)**: Checks syntax validity only; does not audit CVE-2026-80274 version exposure or ACL-expanded open recursion/zone transfers.
- **[DNSViz](https://github.com/dnsviz/dnsviz)**: Live DNSSEC zone validator rather than offline named.conf security hardening linter.
- **[Lynis DNS checks](https://github.com/CISOfy/lynis)**: Basic host-level checks lacking multiline block parsing, ACL indirection resolution, and SARIF 2.1.0 CI integration.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R4 (Security Auditors QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
