# Offline package.json & package-lock.json Supply-Chain Auditor CLI (`P07`)

- **Project ID**: `package-lock-supplychain-lint--gem10a8--p07`
- **Batch**: `20261230-gem-10a8` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `pkg_audit.py`
- **Independent Reviews**: `1`
## Overview
Zero-dependency offline CLI auditing both package.json and package-lock.json (v1/v2/v3) for malicious lifecycle hooks, unpinned/mutable refs, npm: aliases, Damerau-Levenshtein typosquatting, missing SRI integrity, and transitive install scripts.

## Real-World Demand Evidence
npm supply-chain attacks (typosquatting, malicious postinstall hooks, unpinned mutable Git refs, and tampered lockfile resolved URLs) remain a top DevSecOps CI failure mode requiring fast offline gates.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 upgrades: added real package-lock.json auditing (PKG007–PKG009), expanded lifecycle hooks & python3/git:// bypasses, npm: alias inspection, and scoped-package non-FP guard.

## Authoritative References
- [OpenSSF Scorecard — Dependency & Supply Chain Checks](https://securityscorecards.dev/)
- [npm Docs — package-lock.json & Integrity Specification](https://docs.npmjs.com/cli/v10/configuring-npm/package-lock-json)
- [SLSA — Supply-chain Levels for Software Artifacts](https://slsa.dev/spec/v1.0/)
