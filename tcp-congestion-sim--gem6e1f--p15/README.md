# TCP Congestion Control Lab (AIMD Reno vs Delay-Based Vegas) (`P15`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `E`
- **Entrypoint**: `tcp_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D fluid-bottleneck simulator comparing loss-based TCP Reno (AIMD) against delay-based TCP Vegas on solo queuing delay/utilization and mixed Reno+Vegas coexistence fairness.

## Exploratory R&D Verdict
- **Official Verdict**: `有条件成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Verdict: 有条件成立. H1 holds strongly (94.6% mean queue reduction: 1.68 vs 31.09 pkts; 92.59% solo utilization). H2 (Vegas <30% share vs Reno) holds at buf_cap=60, a=2, b=4 (10.72% clean, 18.77% at 2% loss), but Reviewer C proved it breaks at shallow buffers (buf_cap=10: 46.47%-64.85%) or aggressive thresholds (a=10, b=20 at 2% loss: 37.38%). Deterministic clean-link std=0.0 noted.
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Verdict: 有条件成立. H1 holds strongly (94.6% mean queue reduction: 1.68 vs 31.09 pkts; 92.59% solo utilization). H2 (Vegas <30% share vs Reno) holds at buf_cap=60, a=2, b=4 (10.72% clean, 18.77% at 2% loss), but Reviewer C proved it breaks at shallow buffers (buf_cap=10: 46.47%-64.85%) or aggressive thresholds (a=10, b=20 at 2% loss: 37.38%). Deterministic clean-link std=0.0 noted.

## References
- [Brakmo & Peterson (1995) TCP Vegas: End to End Congestion Avoidance on a Global Internet](https://ieeexplore.ieee.org/document/464716)
- [Mo et al. (1999) Analysis and Comparison of TCP Reno and Vegas](https://ieeexplore.ieee.org/document/752178)
- [RFC 5681 — TCP Congestion Control](https://datatracker.ietf.org/doc/html/rfc5681)
