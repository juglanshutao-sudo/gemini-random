# JSON Schema / OpenAPI Directional Breaking-Change Detector (SemVer Verdict)

- **Batch / Slot**: `20261230-g2b7` / `P07`
- **Category**: `C` | **Exploration**: `False` | **Real-Demand**: `True`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: oasdiff/oasdiff, OpenAPITools/openapi-diff, getsentry/json-schema-diff

## V2–V3 Review Fixes
Fixed circular allOf+$ref RecursionError, sort_keys=True enum comparison, and $ref-resolved default checks.
