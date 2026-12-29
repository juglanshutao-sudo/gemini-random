# V0–V3 Iteration Log — P01 (`sparse-cg-vs-gmres-vs-amg-poisson-lab--g6f4--p01`)

- **V0 (Scoping & References)**: Registered slot `P01` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Added Zebra y-line smoother (MG-LineGS); split setup_ms vs solve_ms warmed median timing; fixed GMRES(m) max_matvecs overrun & true residual verification; added Manteuffel shift fallback in IC(0); switched convergence x-axis to work_units with dashed PCG-Jacobi. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
