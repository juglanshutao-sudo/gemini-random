# Ordered In-Memory Index Lab: B+Tree(32) vs SkipList vs Adaptive Radix Tree (ART)

- **Batch / Slot**: `20261230-g4d2` / `P02`
- **Category**: `G` (Exploration R&D)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/run_benchmark.py`
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled ordered-index benchmark comparing B+Tree(32), SkipList, and Adaptive Radix Tree (ART) across sequential, random-sparse, and clustered-prefix 64-bit key distributions (N=5,000, 50% hit / 50% miss, 5-repeat medians).

## Core Mechanism

Exact internal-node binary-search comparison counting in B+Tree, tight-bound prefix pruning in ART range scans, explicit uint64 validation, and theoretical C-struct footprint modeling.

## Verified V2 Benchmark Results

| Workload (N=5,000) | Index | Build (ms) | Point Median (µs) | Point Cmps | Range-50 Median (µs) | C-Struct (B/key) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Sequential | B+Tree(32) | 13.38 | 2.410 | 12.24 | 5.94 | 38.5 |
| Sequential | SkipList | 25.55 | 2.780 | 19.09 | **4.94** | 48.0 |
| Sequential | ART(Adaptive) | **8.82** | **0.795** | **8.00** | 20.55 | **32.3** |
| Random Sparse | B+Tree(32) | **8.01** | 1.104 | 11.84 | 6.60 | **26.1** |
| Random Sparse | SkipList | 18.49 | 1.310 | 16.79 | **5.10** | 48.0 |
| Random Sparse | ART(Adaptive) | 13.44 | **1.014** | **7.50** | 42.29 | 47.0 |
| Clustered Prefix | B+Tree(32) | **16.25** | 2.412 | 12.22 | 6.44 | **38.5** |
| Clustered Prefix | SkipList | 67.88 | 2.793 | 19.10 | **5.29** | 48.0 |
| Clustered Prefix | ART(Adaptive) | 16.52 | **2.146** | **7.00** | 19.64 | 44.4 |

**Key Finding:** ART wins point lookups on every distribution (0.795 µs sequential, 1.014 µs random sparse, 2.146 µs clustered prefix) with <=8 byte comparisons, while linked-leaf B+Tree(32) and SkipList dominate 50-key range scans (4.94–6.60 µs vs ART's 19.64–42.29 µs).

## V2 Adversarial Review Fixes

- Enforced `BPlusTree(order >= 3)` invariant to prevent degenerate split loops.
- Instrumented exact internal-node `_bisect_right` comparison counts instead of omitting binary-search probes.
- Added explicit uint64 bounds validation (`ValueError`) in `AdaptiveRadixTree._encode`.
- Implemented tight-bound prefix pruning in `ART.range_scan` to avoid unnecessary subtree traversal.
- Balanced point lookups to 50% hit / 50% miss across 5-repeat medians and moved the chart legend into a shared top header to eliminate panel overlap.

## How to Run & Verify

```bash
python3 src/run_benchmark.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://db.in.tum.de/~leis/papers/ART.pdf
- https://homepage.divms.uiowa.edu/~ghosh/skip.pdf
- https://github.com/armon/libart
- https://github.com/tidwall/btree.h
