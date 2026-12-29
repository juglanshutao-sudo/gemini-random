# OpenAPI 3.x Breaking-Change Diff CLI (`P06`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `C`
- **Entrypoint**: `openapi_diff.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency OpenAPI 3.x JSON breaking-change detector with recursive $ref resolution across parameters, requestBody required fields, all response status codes, nested object/array schemas, type drift, and enum narrowing.

## Real-Demand Evidence
Backend API teams need fast PR-gate checks to block accidental breaking contract changes (removed fields, narrowed enums, newly required params) before breaking downstream mobile and partner SDKs (oasdiff / openapi-diff ecosystem).

## V2 → V3 Independent Review & Hardening
Reviewer B found V1 only resolved $ref on top-level 200/201 response schemas; V3 adds recursive $ref resolution for path/op parameters, requestBody required bodies/fields, all response status codes, and nested object/array properties (3/3 tests PASS).

## References
- [OpenAPI Specification v3.1.0](https://spec.openapis.org/oas/latest.html)
- [oasdiff — OpenAPI Diff and Breaking Change Detection](https://github.com/Tufin/oasdiff)
- [OpenAPITools openapi-diff](https://github.com/OpenAPITools/openapi-diff)
