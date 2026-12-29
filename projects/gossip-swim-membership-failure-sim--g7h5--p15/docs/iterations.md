# V0–V3 Iteration Log — P15 (`gossip-swim-membership-failure-sim--g7h5--p15`)

- **V0 (Scoping & References)**: Registered slot `P15` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/swim_sim.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Eliminated oracle liveness leak in gossip peer selection; enforced owner-only incarnation increments; added live-node self-refutation for false DEAD gossip and tested 20% packet loss. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
