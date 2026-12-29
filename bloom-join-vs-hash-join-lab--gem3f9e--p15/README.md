# Distributed Bloom-Filtered Semi-Join vs Broadcast & Shuffle Hash Join Lab (`bloom-join-vs-hash-join-lab--gem3f9e--p15`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P15` · **Category**: `E`
- **Entrypoint**: `join_lab.py` · **Independent Reviews**: `3`
- **Official Scientific Verdict**: `有条件成立`

## Overview
10-seed analytical network-cost simulation across 8 nodes comparing Bloom-Filtered Semi-Join (FPR 0.01, 0.02, 0.20) against Broadcast and Shuffle Hash Join over join selectivities s in [0.005, 0.50].

## Independent Audit & V3 Iteration
3/3 Independent Reviewers (A, B, C) verified exact Bloom bit/shuffle math and flagged MB vs MiB docstring mismatch plus analytical-model scope (no physical hash/CPU/skew execution). V3 unified MiB units, added 10-seed SDs, labeled model_type='analytical_network_cost_simulation', and recorded honest verdict 有条件成立 (90.84% cut vs Shuffle at s=0.02; 1.047x crossover above Broadcast at s=0.35; 3.07x FPR=0.20 inflation).

## References
- [Mackert & Lohman (1986) R* Optimizer Validation and Performance Evaluation for Distributed Queries, VLDB](https://www.vldb.org/conf/1986/P149.PDF)
- [Bloom, B. H. (1970) Space/Time Trade-offs in Hash Coding with Allowable Errors, CACM](https://doi.org/10.1145/362686.362692)
- [Apache Spark SQL Adaptive Query Execution & Broadcast/Bloom Joins](https://spark.apache.org/docs/latest/sql-performance-tuning.html)
