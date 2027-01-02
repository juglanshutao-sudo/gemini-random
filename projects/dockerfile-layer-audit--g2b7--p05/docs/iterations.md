# V0–V3 Iteration Log — P05

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (hadolint/hadolint, wagoodman/dive, goodwithtech/dockle).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (CLI Tools Reviewer)) and remediated all high/medium findings: Fixed out-of-order COPY lockfile line tracking for DLA005 and strict target path parsing for BuildKit --mount=type=cache.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
