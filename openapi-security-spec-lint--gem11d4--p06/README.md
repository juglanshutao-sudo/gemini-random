# Offline OpenAPI 3.x OWASP API Security Spec Linter CLI

- **Project ID**: `openapi-security-spec-lint--gem11d4--p06`
- **Batch**: `20261230-gem-11d4` (`P06`, Category `C`)
- **Entrypoint**: `openapi_lint.py`
- **Independent Reviews**: 1

## Overview
Zero-dependency offline CLI auditing OpenAPI 3.x JSON specifications against OWASP API Security Top 10: cleartext HTTP servers, unauthenticated operations, deprecated OAuth2 implicit/password flows, unrestricted additionalProperties, and missing rate-limit headers.

## Real-Demand Evidence
API governance teams routinely gate PRs with offline OpenAPI spec linters to block cleartext endpoints, missing auth definitions, deprecated OAuth2 flows, and mass-assignment schemas before API gateway rollout.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable openapi_lint.py prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: MAJOR V2 hardening: fixed http://localhost.evil.com prefix bypass via urlparse, inspected inline requestBody and typeless/default-open schemas in OAS005, added OAS007 for OAuth2 implicit/password flows, and exempted /health & OPTIONS/HEAD.

## Authoritative References
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
- [OpenAPI Specification v3.1.0](https://spec.openapis.org/oas/v3.1.0)
- [IETF RFC 9700 — Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
