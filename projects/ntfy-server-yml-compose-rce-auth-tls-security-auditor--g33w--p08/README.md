# ntfy server.yml & Compose RCE / Auth / TLS Offline Security Auditor (CVE-2026-39087)

- **Batch / Slot**: `20261231-g33w` / `P08`
- **Category**: `C` (Real-Demand Security Auditor)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Offline static auditor for ntfy Compose and `server.yml` configurations detecting CVE-2026-39087 (< v2.22.0 parseActions RCE), open default access, signup exposure, and plaintext HTTP base-url.

## Verified Results & Verification Notes

Offline CLI verified on vulnerable/hardened fixtures (confirming exact `server.yml` line numbers > 1) plus R4 red-team suite (`v2.22.0-rc1` + `command:` flag bypasses).

## Reference Projects & Gap Analysis

- [GHSA-pqhx-w72w-m393 Advisory](https://github.com/advisories/ghsa-pqhx-w72w-m393) — Official Critical advisory for ntfy `parseActions` RCE; provides no offline YAML/CLI-flag linter.
- [binwiederhier/ntfy Repository](https://github.com/binwiederhier/ntfy) — Upstream server codebase; lacks offline pre-deploy Compose + `server.yml` cross-file security auditing.
- [NVD CVE-2026-39087](https://nvd.nist.gov/vuln/detail/CVE-2026-39087) — Vulnerability record without automated detection of `command:` CLI flag overrides or exact `server.yml` line numbers.

## V2 Adversarial Review Remediations

Reviewed by: R4 (Security Red-Team).

- Replaced hardcoded line `1` on `server.yml` findings with exact `yaml.compose` line numbers (`extract_yaml_key_lines`) and automatic discovery of mounted `server.yml` paths from Compose `volumes:`.
- Added Compose `command:`/`entrypoint:` CLI flag parsing (`--auth-default-access`, `--enable-signup`, `--base-url`) and string `'true'` handling for `enable-signup`.
- Added prerelease-aware semver (`v2.22.0-rc1 < v2.22.0`), `network_mode: host`, and per-entry Compose line numbers.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
