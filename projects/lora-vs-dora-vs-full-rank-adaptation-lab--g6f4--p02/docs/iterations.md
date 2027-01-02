# V0–V3 Iteration Log — P02 (`lora-vs-dora-vs-full-rank-adaptation-lab--g6f4--p02`)

- **V0 (Scoping & References)**: Registered slot `P02` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Fixed in-place B mutation corrupting gA in train_lora; added zero-update guard & bi-subspace alignment (k=true_rank); decoupled task/init seeds across 10 seeds (ddof=1); clamped DoRA mag >= 1e-6; upgraded chart to log-scale MSE + dual-axis alignment. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
