# Online Mean-Shift Change-Point Detection: Shewhart 3σ vs EWMA vs Two-Sided CUSUM Lab

- **Project ID**: `ewma-vs-cusum-drift-detect-lab--gem11d4--p15`
- **Batch**: `20261230-gem-11d4` (`P15`, Category `E`)
- **Entrypoint**: `drift_detect_lab.py`
- **Independent Reviews**: 3

## Overview
12-seed exploratory R&D lab (max_t=4000, matched ARL0 ~365-379) comparing Shewhart 3σ, EWMA Exact-Var, EWMA Steady-State, and Two-Sided CUSUM: at delta=0.5σ EWMA Exact cuts ARL1 by 83.02% and CUSUM by 76.82% (H1 confirmed); at delta=3.0σ Shewhart-EWMA_Exact=+0.58 (H2 falsified due to i=1 exact-var threshold 2.703<3.0), while Shewhart-EWMA_Steady=-0.76 restores Shewhart's lead.

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **Artifacts**: `results.json` (12-seed metrics), `benchmark_plot.png` (visually inspected)

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable drift_detect_lab.py prototype, passed initial syntax/unit tests and 12-seed benchmark + PNG visual check.
- **V2**: Completed 3 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: CRITICAL V2 fix: raised max_t 1500 -> 4000 (ARL0 now 379.45/366.9/365.29) and added EWMA_SteadyState diagnostic arm (Shewhart - EWMA_Steady = -0.76 at 3.0σ) to isolate the i=1 2.703σ mechanism while preserving honest 部分成立 verdict.

## Authoritative References
- [Page (1954) Continuous Inspection Schemes (CUSUM), Biometrika](https://doi.org/10.1093/biomet/41.1-2.100)
- [Roberts (1959) Control Chart Tests Based on Geometric Moving Averages (EWMA), Technometrics](https://doi.org/10.1080/00401706.1959.10489860)
- [Lucas & Saccucci (1990) Exponentially Weighted Moving Average Control Schemes, Technometrics](https://doi.org/10.1080/00401706.1990.10484583)
