# P15 — WAL Group Commit vs Sync-Per-Write vs Periodic Flush Durability Lab

- **Project ID**: `write-coalescing-wal-lab--gem9c4f--p15`
- **Batch**: `20261230-gem-9c4f` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `wal_lab.py` | **Independent Reviews**: `3`
- **Official Verdict**: `有条件成立`

## Overview
12-seed discrete-event WAL durability benchmark (2500 bursty writes, fsync=4ms, overload rho=6.23x) comparing Sync_Per_Write, Group_Commit (with batch fsync overhead), and Periodic_Flush_50ms (with realistic flush completion window).

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: All 3 Independent Reviewers (A, B, C) recommended verdict 有条件成立 because Sync_Per_Write operates in burst overload (rho~6.3x), Periodic_Flush ignored fsync_ms=4.0 flush duration, Group_Commit omitted batch-size overhead, import math sat mid-file, and 0.15ms rounded to 0.1ms on chart.
- **V3 (Fixes & Regression)**: Moved import math to top, added batch-size fsync overhead (4.0+0.02*batch), modeled realistic fsync_ms=4.0 flush window in Periodic_Flush, formatted <1ms labels with .2f, and reported overload rho=6.23x across 12 seeds: Group_Commit achieves 6.21x throughput (1551.8 vs 249.7 wps), 99.90% P99 cut (8.51 vs 8325.92 ms), 0.0 loss; Periodic_Flush achieves 0.15ms P99 with 46.42 writes lost. Official Verdict: 有条件成立.

## Authoritative References
- [DeWitt et al. (1984) Implementation Techniques for Main Memory Database Systems (Group Commit), SIGMOD](https://dl.acm.org/doi/10.1145/602259.602261)
- [PostgreSQL Documentation — Write-Ahead Logging (WAL) & commit_delay](https://www.postgresql.org/docs/current/wal-async-commit.html)
- [SQLite Documentation — Write-Ahead Logging (WAL) Mode](https://www.sqlite.org/wal.html)

## Benchmark Plot
![Benchmark Plot](benchmark_plot.png)
