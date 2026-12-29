# V0–V3 Iteration Log — P07

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (oasdiff/oasdiff, OpenAPITools/openapi-diff, getsentry/json-schema-diff).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (CLI Tools Reviewer)) and remediated all high/medium findings: Fixed circular allOf+$ref RecursionError, sort_keys=True enum comparison, and $ref-resolved default checks.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
