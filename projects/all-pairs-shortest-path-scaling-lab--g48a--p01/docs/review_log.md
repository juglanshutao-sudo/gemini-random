# Adversarial Review & V2 Remediation Log (`P01`)

- **Project**: All-Pairs Shortest Paths (APSP) 4-Algorithm Scaling Lab (`all-pairs-shortest-path-scaling-lab--g48a--p01`)
- **Reviewers**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity)
- **Final Verification**: All V2 unit tests, syntax/CLI checks, and (for exploration labs) 5-instance benchmark CSV/JSON/PNG visual inspections passed.

## Findings & V2 Remediations

- R1 (P0): Rejected NaN/-inf/+inf edge weights and negative n consistently across all 4 solvers; prevented Johnson silent corruption on NaN.
- R2 (P0): Replaced 3-instance max-min range with true 5-instance quartiles (p25_ms, median_ms, p75_ms), added warmup + repeated timings, and deduplicated parallel edges in generators.
- R3 (P1): Replaced symmetric log error bars with positive asymmetric [median-p25, p75-median] intervals, added shared top figure legend, and added Panel 3 note explaining Dijkstra omission on negative weights.

## Honest Environment Disclosure

- Local repository commit & archive delivery only (`completed_local_pending_remote_push`, no GitHub PAT in sandbox).
- Headless Chromium is unavailable in this sandbox (`blocked_by_sandbox_chromium_zygote`); JS files are syntax-checked via `node --check` and Matplotlib PNG charts are visually inspected via `view_file`.
