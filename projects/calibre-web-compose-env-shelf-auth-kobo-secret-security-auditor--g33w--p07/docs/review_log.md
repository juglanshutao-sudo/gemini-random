# Independent Adversarial Review & V2 Remediation Log

- **Project**: `calibre-web-compose-env-shelf-auth-kobo-secret-security-auditor--g33w--p07`
- **Batch / Slot**: `20261231-g33w` / `P07`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R4 (Security Red-Team)

## V1 -> V2 Remediation Summary

- Fixed `CW-004` to fail closed when `FLASK_SECRET_KEY` and non-empty `FLASK_SECRET_KEY_FILE` are both omitted.
- Broadened service matching to `calibre-web`, `calibreweb`, and `cwa` across both `image` and `sname`, preventing vulnerable `4.0.6` CWA forks from passing against `0.6.28`.
- Added structural port reporting, `network_mode: host`, LinuxServer `-ls*` build-tag handling, and per-entry YAML line numbers.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- CLI / fixture / regression verification: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
