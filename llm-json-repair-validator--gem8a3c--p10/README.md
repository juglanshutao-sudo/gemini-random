# Offline LLM JSON Output Repair & Schema Validator CLI (`P10`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `D`
- **Entrypoint**: `json_repair.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency string-aware lexical JSON repair & lightweight JSON Schema validator extracting fenced/prose LLM outputs and fixing trailing commas, Python literals, single quotes, unquoted keys, and truncated delimiters without corrupting string contents.

## Real-Demand Evidence
LLM pipelines frequently break in production on trailing commas, markdown fences, Python booleans, or truncated tool-call JSON responses; deterministic string-safe repair eliminates costly retry loops.

## V2 → V3 Independent Review & Hardening
Reviewer B caught CRITICAL string-unaware regexes corrupting True/False/None, apostrophes, and trailing commas inside double-quoted strings, plus prose '[note]' extraction and bool/int enum bug; V3 replaced regexes with a full string-aware tokenizer and fixed all edge cases (3/3 tests PASS).

## References
- [json_repair (mangiucugna) — Repair Malformed LLM JSON Outputs](https://github.com/mangiucugna/json_repair)
- [RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format](https://datatracker.ietf.org/doc/html/rfc8259)
- [JSON Schema Specification (Draft 2020-12)](https://json-schema.org/draft/2020-12/schema)
