# Epidemic Gossip Protocol Scaling Lab (Push vs Pull vs Push-Pull) (`gossip-epidemic-sim--gem4c8d--p15`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P15` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `gossip_lab.py` | **Independent Reviews**: `3`
- **Exploratory Official Verdict**: **`部分成立`**

## Overview

Exploratory R&D study of synchronous Push, Pull, and Push-Pull epidemic gossip dissemination across cluster sizes N in {64, 128, 256} under 0%, 15%, and 40% packet drop rates x 10 seeds.

## References

- [Demers et al. (1987) Epidemic Algorithms for Replicated Database Maintenance (PODC)](https://dl.acm.org/doi/10.1145/41840.41841)
- [Karp et al. (2000) Randomized Rumor Spreading (FOCS)](https://ieeexplore.ieee.org/document/892324)
- [Jelasity et al. (2007) Gossip-Based Peer Sampling](https://dl.acm.org/doi/10.1145/1275517.1275520)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: 3-Reviewer Verdict: 部分成立. Push-Pull cuts rounds by 43.93% at N=256, 15% loss (17.3 -> 9.7 rounds, 100% convergence) and 34.8% even at 40% loss (22.1 -> 14.4). However (Reviewers A/C), without Karp et al. termination counters, Push-Pull sends +24.8% to +54.9% more total messages than Push-Only.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.

## Benchmark Visualization

![Benchmark](results/gossip_benchmark.png)
