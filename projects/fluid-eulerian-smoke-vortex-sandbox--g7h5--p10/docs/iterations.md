# V0–V3 Iteration Log — P10 (`fluid-eulerian-smoke-vortex-sandbox--g7h5--p10`)

- **V0 (Scoping & References)**: Registered slot `P10` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `index.html`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Implemented curl-based vorticity confinement and dye decay; added cell-index clamping & finite/dt>0 guards; increased projection iterations to 40 and verified >95% divergence reduction. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
