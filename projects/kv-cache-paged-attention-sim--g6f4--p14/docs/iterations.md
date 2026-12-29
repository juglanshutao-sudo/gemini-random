# V0–V3 Iteration Log — P14 (`kv-cache-paged-attention-sim--g6f4--p14`)

- **V0 (Scoping & References)**: Registered slot `P14` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/paged_kv_sim.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Added fork_sequence() exercising real CoW (cow_copies=1); added duplicate seq_id guard; fixed OOM rollback to restore prefix_hits atomically. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
