# Independent Adversarial Review & V2 Remediation Log

- **Project**: `ubjson-draft12-typed-container-wire-codec-engine--g33w--p16`
- **Batch / Slot**: `20261231-g33w` / `P16`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R5 (Systems & Interactive QA)

## V1 -> V2 Remediation Summary

- Wrapped all truncated-buffer `struct.error`, `IndexError`, `UnicodeDecodeError`, and malformed `H` parsing into `UBJSONError`, and added Draft-12 optimized object container (`{$T#N` / `{#N`) + `N` no-op support.
- Switched `H` decoding to strict `decimal.Decimal` (rejecting `'--4'`) and fixed double-escaped binary literals in `src/cli.py` and `tests/test_ubjson.py`.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- CLI / fixture / regression verification: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
