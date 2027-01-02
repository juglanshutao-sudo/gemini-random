# V0–V3 Iteration Log — P02 (`quant-rtn-vs-gptq-vs-awq-int4-lab--g7h5--p02`)

- **V0 (Scoping & References)**: Registered slot `P02` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Fixed critical GPTQ Cholesky factor bug (R = cholesky(inv(H)).T so R.T @ R = H^{-1}, verified to <1e-10); added correlated AR(1) & shifted-outlier regimes with N_cal=1024; unified shared log y-axis and labeled +/-1 SD (10 seeds). Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
