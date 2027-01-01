# Adversarial Review & V2 Remediation Log (P05)

## Reviewer
- **R4 (Security Auditors QA, subagent `c_1a4383a1ffcf55ca`)**: Flagged unhandled CLI file/UTF-8 errors, non-mutually-exclusive `--sarif`/`--json`, commented-line false positives, unscoped port regex matching labels, prerelease version parsing, flat-dict secret overwrite, and `REDIS_URL` `@`-in-path edge case.

## V2 Remediations Applied & Verified
1. Added comment stripping, `ports:` block scoping, prerelease-aware semver parsing, list-based secret tracking (no overwrites), and `urllib.parse.urlparse` authority password check for `REDIS_URL`.
2. Added `add_mutually_exclusive_group()` for `--json`/`--sarif` and clean exit code `1` on missing/unreadable files.
3. Updated `examples/hardened_compose.yml` to use RFC 3986 percent-encoded password (`%23`) and verified `3/3` unit tests + SARIF CLI (`6` findings on insecure fixture, `0` on hardened fixture).
