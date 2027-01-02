# V0–V3 Iteration Log — P14 (`moe-top2-router-loadbalance-sim--g7h5--p14`)

- **V0 (Scoping & References)**: Registered slot `P14` on `lab/coordination`; verified >=3 open-source/paper references (plus public GitHub issues for real-demand slots) with zero overlap against `codex-random` and Batches 1–6.
- **V1 (Runnable Build & Baseline Tests)**: Implemented `src/moe_router_sim.py`, automated tests, and initial benchmarks/charts.
- **V2 (Adversarial Review & Substantive Remediation)**: Addressed independent adversarial review findings: Fixed deterministic tie-breaking bias on uniform logits via seeded jitter + token shuffling; switched Aux-Loss-Free routing to bounded sigmoid affinity + bias; clamped Expert-Choice cap<=T and guarded empty batches. Re-ran all benchmarks/tests and visually inspected regenerated PNG charts (for P01–P04) via `view_file`.
- **V3 (Acceptance & Archival)**: Updated metadata (`project.json`), documentation, batch report, and catalog index; verified 16/16 test suites PASS.
