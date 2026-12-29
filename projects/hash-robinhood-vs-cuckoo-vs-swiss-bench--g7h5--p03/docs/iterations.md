# V0–V3 Iteration Log — P03 (`hash-robinhood-vs-cuckoo-vs-swiss-bench--g7h5--p03`)

- **V0 (Scoping & References)**: Registered slot `P03` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/run_benchmark.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Replaced incomparable slot-vs-group probe counts with unified 64B cache-line fetch accounting; fixed data-loss bugs on failed insert in Robin Hood & Cuckoo (transactional rollback); asserted churn inserts; added p99 panel & 10-seed SD. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
