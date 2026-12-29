# GraphQL SDL Breaking-Change Auditor CLI

- **Batch / Slot**: `20261230-g5e3` / `P05`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/graphql_auditor.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Zero-dependency GraphQL SDL breaking-change CLI auditor supporting block-string/comment lexing, extend type/enum/union merging, recursive covariant/contravariant nullability AST diffing, and CI exit codes.

## Core Mechanism

Single-pass """ block-string + # comment lexer, extend block merging, union/scalar diffing, and recursive type AST for covariant output ([String]! -> [String!]!) vs contravariant input argument checks.

## Verified Results & Findings

Detects breaking field removals, enum value removals, union member removals, argument type tightening, and nested list nullability breaks while safely permitting covariant output tightening.

## V2 Adversarial Review Remediation

- Implemented single-pass """ block-string and # comment lexer so hashes inside descriptions do not corrupt SDL parsing.
- Added extend type/enum/union merging and union/scalar diffing.
- Upgraded type comparison to recursive AST so covariant output tightening ([String]! -> [String!]!) is not falsely flagged as breaking.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified Real-Demand Evidence (2023–2026)

- https://github.com/graphql/graphql-js/issues/5156
- https://github.com/graphql-hive/graphql-inspector/issues/2787
- https://github.com/apollographql/rover/issues/2304

## Verified References

- https://github.com/graphql-hive/graphql-inspector
- https://github.com/graphql/graphql-js
- https://github.com/apollographql/rover
