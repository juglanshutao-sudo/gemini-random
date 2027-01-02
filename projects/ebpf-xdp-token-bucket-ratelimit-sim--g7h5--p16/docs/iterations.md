# V0–V3 Iteration Log — P16 (`ebpf-xdp-token-bucket-ratelimit-sim--g7h5--p16`)

- **V0 (Scoping & References)**: Registered slot `P16` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/ratelimit_sim.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Added strict >0 guards on rate_pps, burst>=1, cost, quantum, and packet sizes; prevented out-of-order timestamps from moving clock backward; added variable-cost GCRA and per-packet equivalence assertion. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
