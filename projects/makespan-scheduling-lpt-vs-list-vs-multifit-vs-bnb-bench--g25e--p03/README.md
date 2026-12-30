# Parallel Machine Makespan Scheduling (P||C_max): List vs LPT vs MULTIFIT vs Exact BnB

> Batch `20261231-g25e` · Slot `P03` · Domain `G` · Category `exploration` · Stage `V3`

## Overview
Empirical and worst-case benchmark of Graham List Scheduling, Longest Processing Time first (LPT), Coffman-Garey-Johnson MULTIFIT, and Exact Branch-and-Bound across uniform, heavy-tail, bimodal, and Graham worst-case adversarial job distributions.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/benchmark.py  # regenerates data/metrics.json & assets/benchmark.png
```

## Benchmark Visualization
![Benchmark Chart](assets/benchmark.png)

## V2 Adversarial Review Highlights

- Added explicit proven_optimal flag, suffix-sum remaining-work lower-bound pruning, and exact load restoration (eliminating backtracking float drift) in schedule_exact_bnb.
- Eliminated cold-cache timing inversion between List-Sched and LPT via 150-repeat perf_counter_ns measurement with warmup.
- Fixed clipped Heavy-Tail upper whisker in benchmark.png via dynamic y-axis headroom, disambiguated 12 seeds vs 14 jobs, and added ratio/runtime IQR stats.

## Authoritative References

- [Graham (1969), Bounds on Multiprocessing Timing Anomalies (SIAM J. Appl. Math.)](https://epubs.siam.org/doi/10.1137/0117039)
- [Coffman, Garey & Johnson (1978), An Application of Bin-Packing to Multiprocessor Scheduling (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0207001)
- [Identical-machines scheduling — Wikipedia](https://en.wikipedia.org/wiki/Identical-machines_scheduling)
- [Longest-processing-time-first scheduling — Wikipedia](https://en.wikipedia.org/wiki/Longest-processing-time-first_scheduling)
