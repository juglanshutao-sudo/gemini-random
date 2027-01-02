# Adversarial Review & V2 Remediation Log — P05 (`linkwarden-env-compose-auth-archive-secret-security-auditor--g30t--p05`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 1 independent security red-team reviewer (R4)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R4 (Security Red-Team)
- Flagged `@sha256:` tag+digest & registry-port & pre-release CVE bypasses, bare/IPv6/non-loopback/`network_mode: host` port bypasses, unaudited `user: root`, reversed `.env` vs Compose precedence, low-entropy secret repetition, missing SARIF `tool.driver.rules`, and silent exit `0` on missing files.
- **V2 Fix**: Patched all bypasses, tightened exact loopback check (`127.0.0.1`/`::1`/`localhost`), added full SARIF 2.1.0 rule definitions, and added dedicated `test_redteam_bypasses_blocked` regression test.
