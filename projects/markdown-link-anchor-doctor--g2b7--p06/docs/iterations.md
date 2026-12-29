# V0–V3 Iteration Log — P06

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (lycheeverse/lychee, remarkjs/remark-validate-links, tcort/markdown-link-check).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (CLI Tools Reviewer)) and remediated all high/medium findings: Fixed inline-code stripping before HTML comment/anchor scanning and balanced-parenthesis local link destination parsing.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
