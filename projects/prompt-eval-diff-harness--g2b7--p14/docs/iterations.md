# V0–V3 Iteration Log — P14

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (promptfoo/promptfoo, UKGovernmentBEIS/inspect_ai, confident-ai/deepeval).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (Interactive & Systems Reviewer)) and remediated all high/medium findings: Added scientific notation support in numeric_tol, markdown JSON fence stripping, and non-vacuous empty-suite regression gate.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
