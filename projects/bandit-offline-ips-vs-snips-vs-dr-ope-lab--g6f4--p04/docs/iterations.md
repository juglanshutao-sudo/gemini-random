# V0–V3 Iteration Log — P04 (`bandit-offline-ips-vs-snips-vs-dr-ope-lab--g6f4--p04`)

- **V0 (Scoping & References)**: Registered slot `P04` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Removed asymmetric reward clipping (eliminated -0.01563 z=-8.43 IPS bias); added 2-fold cross-fitted ridge fit_crossfit_qhat; added ESS & max_w diagnostics; expanded to 100 trials (ddof=1); fixed cdf[:,-1]=1.0 and shared y-axis colors. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
