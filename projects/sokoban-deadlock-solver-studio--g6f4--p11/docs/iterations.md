# V0–V3 Iteration Log — P11 (`sokoban-deadlock-solver-studio--g6f4--p11`)

- **V0 (Scoping & References)**: Registered slot `P11` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–5.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `index.html`, automated tests, and initial benchmarks/charts; all V1 tests passed.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Added strict level validation; implemented straight-wall deadlock detection and 2x2 freeze deadlock pruning in A* search. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
