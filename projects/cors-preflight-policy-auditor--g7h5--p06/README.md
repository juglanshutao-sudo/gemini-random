# CORS Preflight & Origin-Regex Security Auditor CLI

- **Batch**: `20261230-g7h5` | **Slot**: `P06` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/cors_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Static CORS policy and origin-regex auditor detecting wildcard+credentials violations, null origin reflection, top-level regex alternation bypasses, unescaped dots outside character classes, and localhost spoofing.

## Core Mechanism
Top-level alternation splitter verifying anchors on every branch, character-class/escape-aware dot scanner, urlsplit hostname check for localhost, and structured schema validation.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies '^a|b$' alternation bypass detection, 'http://localhost.evil.com' spoof detection, zero false positive on '[a-z0-9.-]', and crash-free schema guards.

## Verified Real-World Demand Evidence
- https://github.com/expressjs/cors/issues/333
- https://github.com/expressjs/cors/issues/330
- https://github.com/rs/cors/issues/170

## Verified References
- https://github.com/chenjj/corscanner
- https://github.com/s0md3v/Corsy
- https://github.com/cyinnove/corser
- https://github.com/AngixBlack/Corscan
