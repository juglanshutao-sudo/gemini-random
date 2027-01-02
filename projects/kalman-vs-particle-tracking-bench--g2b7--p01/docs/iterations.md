# V0–V3 Iteration Log — P01

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (rlabbe/filterpy, dstl/Stone-Soup, nchopin/particles).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (3 independent reviewers (Problem/Fairness, Math/Code, Stats/Counterexamples)) and remediated all high/medium findings: Fixed symmetric 50/50 bimodal prior & midpoint EKF/UKF, nonnegative UKF weights + S floor, exact PF likelihood parity.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`verified_via_view_file`).
