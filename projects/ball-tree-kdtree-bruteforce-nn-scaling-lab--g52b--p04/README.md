# Exact Nearest-Neighbor Search Scaling Lab: Brute-Force vs KD-Tree vs Metric Ball-Tree

**Batch**: `20270102-g52b` | **Slot**: `P04` | **Category**: `F` | **Status**: `V3`

## Overview
Pure-Python exact 1-NN benchmark comparing Brute-Force linear scan, axis-aligned KD-Tree, and metric Ball-Tree across 2D uniform spatial, 8D clustered manifold, and 16D uniform high-dimensional (Curse of Dimensionality) datasets.

## Key Result
At N=2400 (40-query batch), KD-Tree achieves 72.5x speedup in 2D (1.10 ms vs 79.91 ms BF, 0.66% points evaluated) and 11.7x in 8D clustered (7.49 ms vs 87.52 ms, 9.65% evals), while in 16D uniform both trees hit the Curse of Dimensionality (~99-100% evals) and run slower than Brute-Force (107.78 ms KD-Tree, 163.49 ms Ball-Tree vs 99.49 ms BF).

## Benchmark Visualization (V2 Verified)
![Benchmark Scaling Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- [scikit-learn KDTree & BallTree](https://scikit-learn.org/stable/modules/neighbors.html) — *Gap*: scikit-learn compiles Cython trees; our pure-Python lab exposes exact evaluated-point fractions alongside build_ms and query_ms crossovers.
- [SciPy scipy.spatial.cKDTree](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.html) — *Gap*: SciPy focuses on C++ KD-Trees without metric Ball-Tree head-to-head pruning metrics across 2D/8D/16D regimes.
- [Omohundro (1989) — Five Balltree Construction Algorithms](https://icsi.berkeley.edu/icsi/node/2592) — *Gap*: Introduces Ball-Tree spatial indexing; our lab empirically benchmarks its construction overhead and high-D pruning collapse against KD-Tree and brute force.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + 36-row V2 benchmark + view_file visual check
- **Review Summary**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 fixed leaf_size<=0/empty-dim crashes, dimension mismatch & NaN query checks, removed redundant sqrt in BallTree leaf loop, added exact NN distance equality assertions and meta/build_ms reporting; visual check passed.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
