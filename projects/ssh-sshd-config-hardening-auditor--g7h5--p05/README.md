# OpenSSH sshd_config Hardening Auditor CLI

- **Batch**: `20261230-g7h5` | **Slot**: `P05` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/ssh_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Offline OpenSSH sshd_config auditor enforcing first-match-wins global semantics, quote-aware parsing, negated algorithm removals (-alg), Match block tracking, and weak crypto detection.

## Core Mechanism
shlex quote/comment-aware parser, OpenSSH first-match-wins duplicate shadowing detector (SSH011), prefix-aware Kex/Cipher/MAC list evaluation, and MaxAuthTries range validation.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies quoted 'yes' detection, shadowed duplicate global directives (SSH011), MaxAuthTries=0 rejection, and zero false positives on '-diffie-hellman-group1-sha1' removals.

## Verified Real-World Demand Evidence
- https://github.com/dev-sec/ssh-baseline/issues/218
- https://github.com/Dokploy/dokploy/issues/2478
- https://github.com/jtesta/ssh-audit/issues/314

## Verified References
- https://github.com/jtesta/ssh-audit
- https://github.com/mirmueezakhtar/sshd-config-auditor
- https://github.com/jvch0512/sshd-audit
- https://github.com/trebaud/Security-audit-CLI
