# Adversarial Review & V2 Remediation Log — P09 (`actual-budget-env-compose-openid-password-tls-security-auditor--g31u--p09`)

- **Batch**: `20261231-g31u`
- **Reviewers**: 1 independent Security Red-Team reviewer (R4)
- **Visual Verification**: `not_applicable_cli_sarif`

## V1 -> V2 Remediation Summary
Fixed `AUTH-001` to flag omitted or empty `ACTUAL_ALLOWED_LOGIN_METHODS` when `ACTUAL_LOGIN_METHOD=openid`; fixed `NET-003` to inspect comma-separated proxy lists and `::/0`; fixed `TLS-001` to catch `ACTUAL_HOSTNAME=::` or unset default public bind; updated hardened example.

## V2 Verification Results
- **Tests**: 4/4 `unittest` (including V2 red-team bypass regression suite) + SARIF 2.1.0 exit code 2 verified.

## Environment Disclosures
- `completed_local_pending_remote_push`: No GitHub PAT is configured in the sandbox; full multi-branch repository archive delivered locally for one-line push.
- Headless Chromium is unavailable in the sandbox (`blocked_by_sandbox_chromium_zygote`); all 4 Exploration R&D `assets/benchmark.png` charts were directly visually inspected in V1 and V2, and Web UIs were validated via `node --check web/app.js` and Python `unittest`.
