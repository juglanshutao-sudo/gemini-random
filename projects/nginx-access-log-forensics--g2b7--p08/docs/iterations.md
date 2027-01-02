# V0–V3 Iteration Log — P08

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (allinurl/goaccess, lebinh/ngxtop, tstack/lnav).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (CLI Tools Reviewer)) and remediated all high/medium findings: Fixed malformed timestamp ValueError crash, tightened word-boundary bot UA regex, and isolated bot traffic from 5xx spike detection.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
