# Calibre-Web & CWA Shelf Authorization / Kobo Secret Offline Security Auditor (CVE-2026-162114 & CVE-2026-7713)

- **Batch / Slot**: `20261231-g33w` / `P07`
- **Category**: `C` (Real-Demand Security Auditor)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Offline Compose/env auditor for Calibre-Web (< 0.6.28) and Calibre-Web-Automated (<= 4.0.6) detecting shelf authz flaws, Kobo token bypasses, missing Flask secrets, and public port exposure.

## Verified Results & Verification Notes

Offline CLI verified on vulnerable/hardened fixtures plus R4 red-team suite (custom CWA fork `4.0.6` and omitted `FLASK_SECRET_KEY` fail-closed test).

## Reference Projects & Gap Analysis

- [GHSA-2g8m-qg44-jfmp Advisory](https://github.com/advisories/GHSA-2g8m-qg44-jfmp) — Official advisory for Calibre-Web `/shelf/<id>/<sort>` missing authorization; no Compose/env auditor.
- [GHSA-4hgq-jjgj-6jwm Advisory](https://github.com/advisories/GHSA-4hgq-jjgj-6jwm) — Official advisory for Calibre-Web-Automated Kobo auth-token improper authorization.
- [Calibre-Web 0.6.28 Release](https://github.com/janeczku/calibre-web/releases/tag/0.6.28) — Upstream patch release; lacks CI checks for omitted `FLASK_SECRET_KEY` or custom CWA fork naming.
- [Calibre-Web-Automated Repo](https://github.com/crocodilestick/Calibre-Web-Automated) — CWA deployment templates without automated fail-closed secret & reverse-proxy allowlist auditing.

## V2 Adversarial Review Remediations

Reviewed by: R4 (Security Red-Team).

- Fixed `CW-004` to fail closed when `FLASK_SECRET_KEY` and non-empty `FLASK_SECRET_KEY_FILE` are both omitted.
- Broadened service matching to `calibre-web`, `calibreweb`, and `cwa` across both `image` and `sname`, preventing vulnerable `4.0.6` CWA forks from passing against `0.6.28`.
- Added structural port reporting, `network_mode: host`, LinuxServer `-ls*` build-tag handling, and per-entry YAML line numbers.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
