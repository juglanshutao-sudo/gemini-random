# TypeScript tsconfig.json Strictness & ESM/CJS Drift Auditor CLI

- **Batch**: `20261230-g7h5` | **Slot**: `P08` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/tsconfig_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
JSONC-aware TypeScript configuration auditor detecting strict-flag weakenings, package.json type='module' vs CommonJS/omitted module drift, legacy moduleResolution=node10, and transpiler hazards.

## Core Mechanism
Single-pass JSONC state machine stripping comments and trailing commas strictly outside string literals, strict sub-flag override audit (TS009), and structured JSON/schema error guards.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies ',}' preserved inside JSONC strings, strict=true + strictNullChecks=false caught (TS009), omitted module under type='module' caught (TS003), and non-object root guard.

## Verified Real-World Demand Evidence
- https://github.com/vitest-dev/vitest/issues/10517
- https://github.com/microsoft/TypeScript/issues/62365
- https://github.com/arethetypeswrong/arethetypeswrong.github.io/issues/112

## Verified References
- https://github.com/arethetypeswrong/arethetypeswrong.github.io
- https://github.com/publint/publint
- https://github.com/wjohnsto/tsconfig-lint
