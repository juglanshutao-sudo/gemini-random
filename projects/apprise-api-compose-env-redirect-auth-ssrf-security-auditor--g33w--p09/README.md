# Apprise API Redirect Auth-Leak & SSRF Offline Security Auditor (CVE-2026-59180)

- **Batch / Slot**: `20261231-g33w` / `P09`
- **Category**: `C` (Real-Demand Security Auditor)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Offline Compose/env auditor for Apprise API detecting CVE-2026-59180 (< v1.11.0 cross-origin redirect auth leak), insecure webhook schemes, unlocked stateful config, and excessive recursion limits.

## Verified Results & Verification Notes

Offline CLI verified on vulnerable/hardened fixtures plus R4 red-team suite (`v1.11.0-rc1`, `json://` metadata SSRF URL, whitespace-padded `APPRISE_RECURSION_MAX: ' 2 '`).

## Reference Projects & Gap Analysis

- [GHSA-856c-92hv-3vxx Advisory](https://github.com/advisories/GHSA-856c-92hv-3vxx) — Official advisory for Apprise cross-origin HTTP redirect auth header leakage; no offline Compose scanner.
- [caronc/apprise Repository](https://github.com/caronc/apprise) — Upstream Apprise repository; lacks CI static auditing for `json://`/`form://`/`get://` insecure schemes and recursion thresholds.
- [ntfy/Apprise Integration Issue #99](https://github.com/binwiederhier/ntfy/issues/99) — Real-world self-hosted notification integration context illustrating webhook URL & auth credential exposure risks.

## V2 Adversarial Review Remediations

Reviewed by: R4 (Security Red-Team).

- Expanded `APPR-002` to inspect Apprise custom insecure webhook schemes (`json://`, `form://`, `xml://`, `get://`, `post://`, `put://`, `del://`, URL-encoded `http%3a`).
- Aligned `APPR-004` threshold with remediation (`> 1` after `.strip()`), handled `y`/`n` truthy/falsy flags and `APPRISE_DEBUG` alongside `APPRISE_ADMIN`.
- Added prerelease-aware semver (`v1.11.0-rc1 < v1.11.0`), `network_mode: host`, structural port reporting, and per-entry YAML line numbers.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
