# P02 · Probabilistic Set Membership Benchmark (Bloom vs Counting Bloom vs Cuckoo vs Xor8)

- **Batch**: `20261230-g3c9` | **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Exploration R&D
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview
Space-FPR-latency benchmark comparing Standard Bloom, 4-bit Counting Bloom, 8-bit/11-bit Cuckoo Filters, and static Xor8 Filters across N=500, 2000, 5000 keys.

## Core Mechanism
Occupancy-aware Cuckoo theoretical FPR, rollback-safe cuckoo eviction, sticky 4-bit counter saturation guard, independent SplitMix64 Xor8 hashes, and 5-repeat median query latency.

## Key Results & Verification
- **At `N=5000` keys (0 false negatives across all filters)**:
  - `Xor8Static`: lowest space at `9.92 bits/key`, `0.39%` empirical FPR (matches `0.391%` theory), static build `96.38 ms`.
  - `StandardBloom`: `11.54 bits/key`, `0.395%` empirical FPR, mutable but non-deletable.
  - `Cuckoo11b(MatchedFPR)`: `18.02 bits/key`, `0.23%` empirical FPR (theory `0.238%`), deletable, `1.352 us` median negative lookup.
  - `CountingBloom4b`: `46.17 bits/key`, `0.395%` FPR, deletable (2.56x larger than Cuckoo11b).

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/run_benchmark.py`

## Verified References
- https://github.com/FastFilter/xorfilter
- https://github.com/efficient/cuckoofilter
- https://github.com/bits-and-blooms/bloom

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
