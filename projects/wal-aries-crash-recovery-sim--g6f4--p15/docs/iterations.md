# V0–V3 Iteration Log — P15 (`wal-aries-crash-recovery-sim--g6f4--p15`)

- **V0 (Scoping & References)**: Registered slot `P15` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/aries_wal.py`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Added transaction abort(), fuzzy checkpoint(), and recover(crash_after_undos=...) fault-injection test verifying CLR idempotency across crashes during undo. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
