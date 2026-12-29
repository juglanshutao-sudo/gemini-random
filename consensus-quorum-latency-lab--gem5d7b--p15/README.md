# Geo-Distributed Quorum Replication Tail-Latency & Availability Lab (`consensus-quorum-latency-lab--gem5d7b--p15`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P15` | **Category**: `E`
- **Entrypoint**: `quorum_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`

## Summary
10-seed discrete-event simulation of 5-region asymmetric vs majority quorums (W5/R1, W4/R2, W3/R3, W2/R4) under log-normal RTT jitter and single-region outage.

## Exploratory R&D Official Verdict (3 Independent Reviewers)
- **Official Verdict**: `部分成立`
- **Chart**: `benchmark_plot.png` (visually verified)
- **Raw Data**: `results.json`

## Independent Review & V3 Iteration
Unanimous 3/3 Reviewer Verdict: 部分成立. H1 FAILS both clauses: healthy W4/R2 cuts read p99 by 33.93% (112.08 vs 169.63 ms, < 40%) with write p99 ratio 1.655x (281.53 vs 170.11 ms, > 1.5x). H2 PASSES all 3 clauses: under 1 remote outage, W5/R1 write avail=0.0, W3/R3 read p99 inflates +11.97% (<=25%), and W4/R2 write p99 inflates +71.08% (>=35%, zero straggler hedging).

## References
- [Howard, Malkhi & Spiegelman (2017) Flexible Paxos: Quorum Intersection Revisited](https://arxiv.org/abs/1608.06696)
- [DeCandia et al. (2007) Dynamo: Amazon's Highly Available Key-value Store, SOSP](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
- [Dean & Barroso (2013) The Tail at Scale, CACM 56(2)](https://research.google/pubs/the-tail-at-scale/)
