# V0–V3 Iteration Log — P04 (`bo-gp-ei-vs-tpe-vs-cmaes-blackbox-lab--g7h5--p04`)

- **V0 (Scoping & References)**: Registered slot `P04` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Removed oracle noise leakage from GP-EI and switched to posterior-mean incumbent; upgraded CMA-ES with full CSA (p_sigma) + rank-1 (p_c) + rank-mu updates; added uniform prior & 256 candidates to TPE; renamed Sobol-LHS to LHS-Random and reported medians/IQRs. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
