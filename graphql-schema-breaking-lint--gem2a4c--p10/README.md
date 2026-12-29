# Offline GraphQL SDL Schema Breaking-Change & Deprecation Diff CLI

- **Project ID**: `graphql-schema-breaking-lint--gem2a4c--p10`
- **Batch**: `20261230-gem-2a4c` (`P10`, Category `D`)
- **Entrypoint**: `gql_diff.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Zero-dependency offline CLI diffing two GraphQL SDL schemas for breaking removals (types/scalars/unions/enums/fields/args), input vs output nullability flips, new required inputs/args, and @deprecated without reason.

## Real Demand Evidence
API platform teams need lightweight CI schema-evolution checks (comparable to GraphQL Inspector) that run offline without Node/Apollo Studio lock-in.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer C flagged CRITICAL bug where 'extend type' overwrote base definitions, missing union/scalar removal checks, and escaped backslash quote handling.
- **V3**: Implemented extend type/input/interface/enum merging, added union member removal (GQL009) & scalar removal (GQL001), fixed quote-escape counting, and passed self-tests including extend/union.

## Authoritative References
- [GraphQL Specification (October 2021)](https://spec.graphql.org/October2021/)
- [GraphQL Inspector — Breaking Change Rules](https://the-guild.dev/graphql/inspector/docs/essentials/diff)
- [Apollo GraphOS Schema Checks Reference](https://www.apollographql.com/docs/graphos/delivery/schema-checks/)
