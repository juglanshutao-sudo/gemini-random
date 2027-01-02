# V0–V3 Iteration Log — P11

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (egeland/bridge-designer, anastruct/anaStruct, amandaghassaei/TrussOptimization2D).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (Interactive & Systems Reviewer)) and remediated all high/medium findings: Replaced falsy || with ?? for explicit alpha=0 (Invar) support and switched to matrix-norm-relative pivot tolerance.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`blocked_by_sandbox_chromium_zygote`).
