# Open-Addressing Hash Table Lab: Linear vs Robin Hood vs 4-Way Cuckoo vs SwissTable

- **Batch**: `20261230-g7h5` | **Slot**: `P03` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
10-seed unified 64B cache-line benchmark comparing Linear Probing, Robin Hood (backward-shift delete), 4-Way Bucketized Cuckoo, and SwissTable control-byte groups across load factors 0.50-0.94 and tombstone churn.

## Core Mechanism
Unified 64B cache-line fetch model (8 slots/line sequential vs 1 random line/bucket vs ctrl-group + H2-match fetches), full-table rollback guards in Robin Hood & Cuckoo, and 3-panel mean/p99/churn visualization.

## Verified V2/V3 Benchmark & Test Results
M=4096, 10 seeds, alpha=0.94: Robin-Hood miss mean 1.99 lines (p99=5.0), Cuckoo-4Way 2.00 (p99=2.0), SwissTable-Sim 9.44 (p99=43.6), Linear-Probing 15.63 (p99=81.2). Post-churn (alpha=0.75): Robin-Hood 1.23 vs Linear-Probing 7.62.

## Verified References
- https://github.com/abseil/abseil-cpp/blob/master/absl/container/flat_hash_map.h
- https://github.com/martinus/robin-hood-hashing
- https://github.com/martinus/unordered_dense
- https://github.com/efficient/libcuckoo
- https://www.rasmuspagh.net/papers/cuckoo.pdf
