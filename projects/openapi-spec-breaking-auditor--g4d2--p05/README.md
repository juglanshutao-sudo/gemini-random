# OpenAPI 3.x Spec Breaking-Change & Schema Auditor CLI

- **Batch / Slot**: `20261230-g4d2` / `P05`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/openapi_auditor.py`
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Zero-dependency OpenAPI 3.x breaking-change CLI auditing removed endpoints, newly required parameters, response schema narrowing, and security regressions with internal `$ref` resolution and path-level parameter merging.

## Core Mechanism

Cycle-safe `#/components/parameters/...` `$ref` resolver, path-level + operation-level parameter merging, JSON `null` security guards, and SARIF/JSON/text output.

## V2 Adversarial Review Fixes

- Guarded JSON `null` `security` blocks so explicit anonymous overrides do not crash or misreport regressions.
- Implemented cycle-safe internal `#/components/parameters/...` `$ref` resolution.
- Merged path-level parameters with operation-level overrides before diffing required/type changes.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/oasdiff/oasdiff/issues/1325
- https://github.com/stoplightio/spectral/issues/2771
- https://github.com/Redocly/redocly-cli/issues/1546
