# Adversarial Review & V2 Remediation Log (`P03`)

- **Project**: Graph Coloring Quality & Scaling Lab (Greedy, Welsh-Powell, DSATUR, Exact B&B) (`graph-coloring-dsatur-backtracking-scaling-lab--g48a--p03`)
- **Reviewers**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity)
- **Final Verification**: All V2 unit tests, syntax/CLI checks, and (for exploration labs) 5-instance benchmark CSV/JSON/PNG visual inspections passed.

## Findings & V2 Remediations

- R1 (P1): Added explicit self-loop rejection across all coloring algorithms (self-loops are uncolorable) and exposed explicit optimal flag in Exact DSATUR B&B when node_limit is hit instead of silent truncation.
- R2 (P0): Upgraded to 5-instance true quartiles (p25_ms, median_ms, p75_ms) with warmup + repeated timing loops.
- R3 (P0): Applied sharey='row' across both runtime and color-count rows for apples-to-apples visual comparison, removed log-scale error bar plunges, and added shared top legend.

## Honest Environment Disclosure

- Local repository commit & archive delivery only (`completed_local_pending_remote_push`, no GitHub PAT in sandbox).
- Headless Chromium is unavailable in this sandbox (`blocked_by_sandbox_chromium_zygote`); JS files are syntax-checked via `node --check` and Matplotlib PNG charts are visually inspected via `view_file`.
