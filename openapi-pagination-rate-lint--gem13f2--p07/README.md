# OpenAPI REST Pagination, Rate-Limit & RFC 9457 Governance Linter

- **Project ID**: `openapi-pagination-rate-lint--gem13f2--p07`
- **Batch**: `20261230-gem-13f2` (`P07`)
- **Category**: `C` — 工程审计与开发工具
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Zero-dependency OpenAPI 3.x JSON governance linter with local #/components $ref resolution checking kebab-case paths, collection GET pagination (excluding singleton /health & /metrics), 429 + Retry-After contracts, header Idempotency-Key on POST, and RFC 9457 Problem Details.

## Real-Demand Evidence

API platform teams enforce pagination, 429 Retry-After, Idempotency-Key, and RFC 9457 Problem Details in CI to prevent unbounded list queries and unsafe payment/order retries across microservice OpenAPI specs.

## How to Run

```bash
python3 api_design_lint.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `api_design_lint.py` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Added cycle-safe local #/components $ref resolution for parameters/responses/headers, excluded common singleton GET paths (/health, /metrics, /me, /status) from API-002, enforced in=='header' for Idempotency-Key, and reported all non-RFC-9457 error status codes.

## References

- [RFC 9457 — Problem Details for HTTP APIs](https://datatracker.ietf.org/doc/html/rfc9457)
- [OpenAPI Specification v3.1.0](https://spec.openapis.org/oas/v3.1.0)
- [Google API Improvement Proposals (AIP-158 Pagination & AIP-155 Idempotency)](https://google.aip.dev/158)
