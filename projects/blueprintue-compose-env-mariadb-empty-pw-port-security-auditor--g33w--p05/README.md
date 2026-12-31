# blueprintUE Self-Hosted Offline Docker Compose & Env Security Auditor (CVE-2026-126812)

- **Batch / Slot**: `20261231-g33w` / `P05`
- **Category**: `C` (Real-Demand Security Auditor)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Offline static security auditor detecting CVE-2026-126812 (GHSA-2qmp-cjw7-vvxj) MariaDB empty root password, exposed port 3306, weak secrets, and debug flags in blueprintUE Self-Hosted deployments with SARIF 2.1.0 output.

## Verified Results & Verification Notes

Offline CLI verified on vulnerable/hardened fixtures plus R4 red-team bypass regression suite (`env_file:`, `percona:8.0`, `4.3.7-rc1`, `13306:8080` FP guard, `network_mode: host`).

## Reference Projects & Gap Analysis

- [GHSA-2qmp-cjw7-vvxj Advisory](https://github.com/advisories/GHSA-2qmp-cjw7-vvxj) — Official advisory documenting critical unauthenticated MariaDB root access in blueprintUE < 4.3.7; provides no automated CI scanner.
- [blueprintue-self-hosted-edition](https://github.com/blueprintue/blueprintue-self-hosted-edition) — Upstream self-hosted repository; lacks a standalone offline Compose/env_file linter with SARIF 2.1.0 and CI exit codes.
- [NVD CVE-2026-126812](https://nvd.nist.gov/vuln/detail/CVE-2026-126812) — Vulnerability record without automated structural port/env_file validation for custom DB service names.

## V2 Adversarial Review Remediations

Reviewed by: R4 (Security Red-Team).

- Unified all MariaDB/MySQL empty-password env aliases (`MYSQL_*`, `MARIADB_*`) across `.env`, `database.env`, and Compose `env_file:` with deduplication.
- Replaced substring `'3306' in str(p)` with structural `parse_port_entry()` + `network_mode: host` detection (eliminating `13306:8080` false positives) and rejected empty `MYSQL_ROOT_PASSWORD_FILE: ''` bypasses.
- Added prerelease-aware semver (`4.3.7-rc1 < 4.3.7`), digest-pinned false-positive guard, and per-entry YAML line numbers.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
