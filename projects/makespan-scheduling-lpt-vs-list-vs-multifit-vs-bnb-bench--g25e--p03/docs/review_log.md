# Independent Adversarial Review & V2 Remediation Log — P03 (Parallel Machine Makespan Scheduling (P||C_max): List vs LPT vs MULTIFIT vs Exact BnB)

- **Batch**: `20261231-g25e`
- **Stage**: `V3` (Post-remediation verified)
- **Independent Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Stats)

## V2 Remediations Applied & Verified

- Added explicit proven_optimal flag, suffix-sum remaining-work lower-bound pruning, and exact load restoration (eliminating backtracking float drift) in schedule_exact_bnb.
- Eliminated cold-cache timing inversion between List-Sched and LPT via 150-repeat perf_counter_ns measurement with warmup.
- Fixed clipped Heavy-Tail upper whisker in benchmark.png via dynamic y-axis headroom, disambiguated 12 seeds vs 14 jobs, and added ratio/runtime IQR stats.

## Final Verification
- `python3 -m unittest discover -s tests`: **PASS**
- `assets/benchmark.png`: Visually inspected in V1 and re-verified after V2 fixes via `view_file` (**PASS**).
