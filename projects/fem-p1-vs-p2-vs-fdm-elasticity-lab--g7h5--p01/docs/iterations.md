# V0–V3 Iteration Log — P01 (`fem-p1-vs-p2-vs-fdm-elasticity-lab--g7h5--p01`)

- **V0 (Scoping & References)**: Registered slot `P01` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Switched convergence order to exact h1/h2 ratio (eliminating -0.56% DOF-ratio bias); replaced dense O(N^3) solves with banded tridiagonal/pentadiagonal solves + assembly timing; added odd-DOF ValueError guard and accuracy-vs-time Pareto plot. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
