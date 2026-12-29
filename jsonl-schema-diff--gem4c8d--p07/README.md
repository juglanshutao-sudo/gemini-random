# JSONL Schema Diff (`jsonl-schema-diff--gem4c8d--p07`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P07` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `jsonl_diff.py` | **Independent Reviews**: `1`

## Overview

Streaming JSONL/NDJSON schema inference and breaking-change diff CLI with recursive nested object path flattening, array element type unions, nullability regression checks, and CI exit codes.

## Real-Demand Evidence

LLM fine-tuning datasets, event logs, and ETL pipelines exchange NDJSON/JSONL snapshots where silent nested field removals, type drift (e.g. int->str), or nullability regressions break downstream consumers (cf. DuckDB sniff_json, Great Expectations, genson).

## References

- [GenSON — JSON Schema Generator](https://github.com/wolverdude/GenSON)
- [Great Expectations — Data Quality Schema Validation](https://greatexpectations.io/)
- [JSON Lines Specification](https://jsonlines.org/)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer B verified bool-vs-int and nullability tracking and caught MAJOR omission of nested objects/arrays; V2->V3 added recursive dotted-path flattening, array element type unions (list<T>), baseline_bad_lines reporting, and nested-drift unit tests.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
