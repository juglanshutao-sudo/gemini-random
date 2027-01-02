# V0–V3 Iteration Log — P04

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (dedalusProject/dedalus, clawpack/pyclaw, spectralDNS/shenfun).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (3 independent reviewers (Problem/Fairness, Math/Code, Stats/Counterexamples)) and remediated all high/medium findings: Fixed exact MUSCL slope-limiter division-by-zero on negative plateaus, replaced hermgauss with overflow-free log-space uniform Cole-Hopf quadrature, updated docstring.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`verified_via_view_file`).
