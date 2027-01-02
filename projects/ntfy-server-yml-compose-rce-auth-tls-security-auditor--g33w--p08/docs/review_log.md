# Independent Adversarial Review & V2 Remediation Log

- **Project**: `ntfy-server-yml-compose-rce-auth-tls-security-auditor--g33w--p08`
- **Batch / Slot**: `20261231-g33w` / `P08`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R4 (Security Red-Team)

## V1 -> V2 Remediation Summary

- Replaced hardcoded line `1` on `server.yml` findings with exact `yaml.compose` line numbers (`extract_yaml_key_lines`) and automatic discovery of mounted `server.yml` paths from Compose `volumes:`.
- Added Compose `command:`/`entrypoint:` CLI flag parsing (`--auth-default-access`, `--enable-signup`, `--base-url`) and string `'true'` handling for `enable-signup`.
- Added prerelease-aware semver (`v2.22.0-rc1 < v2.22.0`), `network_mode: host`, and per-entry Compose line numbers.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- CLI / fixture / regression verification: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
