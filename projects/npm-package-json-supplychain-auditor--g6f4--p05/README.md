# npm package.json & Lockfile Supply-Chain Auditor CLI

- **Batch**: `20261230-g6f4` | **Slot**: `P05` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/npm_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Zero-dependency static CLI auditing package.json and package-lock.json (v1/v2/v3) for malicious lifecycle hooks, remote-fetch payloads, typosquatting (including npm: aliases), unpinned dependencies, and missing lockfile integrity.

## Core Mechanism
Recursive v1/v2/v3 lockfile walker with link/None guards, Damerau-Levenshtein typosquatting detector covering peerDependencies/overrides/resolutions and npm: aliases, and expanded hook/payload regex scanner.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS (2/2 suites): verifies preuninstall/curl/node-fetch payload detection, v1 lockfile missing integrity, npm: alias typosquatting, and workspace link false-positive suppression.

## Verified Real-World Demand Evidence
- https://github.com/npm/cli/issues/8586
- https://github.com/npm/cli/issues/8698
- https://github.com/nrwl/nx/issues/32522

## Verified References
- https://github.com/KoblerS/np-audit
- https://github.com/drodil/depspector
- https://github.com/digi4care/shai-scan
- https://github.com/TreRB/npm-postinstall-audit
