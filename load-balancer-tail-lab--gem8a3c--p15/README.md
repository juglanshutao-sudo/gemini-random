# Load Balancer Tail Latency Lab (Power-of-Two-Choices vs RR vs Random) (`P15`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `E`
- **Entrypoint**: `lb_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D discrete-event cluster simulator (M=16 servers, 85% util, 10 seeds) testing Power-of-Two-Choices JSQ(2) vs Random, Round-Robin, and Full JSQ under heavy-tailed service times and stale queue telemetry (D=20 herd effect).

## Exploratory R&D Verdict
- **Official Verdict**: `成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Unanimous Verdict: 成立. H1 decisively confirmed: fresh JSQ(2) p99=40.42 cuts tail latency by 69.55% vs Random (132.73, >=40%) and 59.59% vs Round-Robin (100.01, >=25%). H2 decisively confirmed: under D=20 stale telemetry, Full JSQ spikes +146.29% (24.63->60.66, >=50%) while JSQ(2) rises only +13.67% (40.42->45.94), inverting the ranking. Reviewer C's sweep confirmed crossover between D=5 and D=20 and noted uniform service-time boundary caveat (+10.5% vs RR).
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Unanimous Verdict: 成立. H1 decisively confirmed: fresh JSQ(2) p99=40.42 cuts tail latency by 69.55% vs Random (132.73, >=40%) and 59.59% vs Round-Robin (100.01, >=25%). H2 decisively confirmed: under D=20 stale telemetry, Full JSQ spikes +146.29% (24.63->60.66, >=50%) while JSQ(2) rises only +13.67% (40.42->45.94), inverting the ranking. Reviewer C's sweep confirmed crossover between D=5 and D=20 and noted uniform service-time boundary caveat (+10.5% vs RR).

## References
- [Mitzenmacher (2001) The Power of Two Choices in Randomized Load Balancing](https://ieeexplore.ieee.org/document/963420)
- [Mitzenmacher (2000) How Useful Is Old Information? (Herd Effect in Load Balancing)](https://ieeexplore.ieee.org/document/841796)
- [Dean & Barroso (2013) The Tail at Scale (Communications of the ACM)](https://cacm.acm.org/research/the-tail-at-scale/)
