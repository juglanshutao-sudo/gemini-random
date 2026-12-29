# P04 · ANN Recall-Latency-Evaluation Benchmark (Exact vs IVF-Flat vs LSH-SimHash vs HNSW)

- **Batch**: `20261230-g3c9` | **Category**: `E` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Exploration R&D
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview
Pure-Python/NumPy ANN benchmark comparing Exact Brute Force, IVF-Flat, LSH-SimHash, and HNSW on Recall@10 vs distance evaluations and wall-clock latency.

## Core Mechanism
Fair distance-evaluation accounting (including LSH hyperplane dot products and HNSW entry-point deduplication) paired with dual-panel Algorithmic Evals vs Python Wall-Clock visualization.

## Key Results & Verification
- **Algorithmic Evaluations (`N=4000`, `D=32`)**: HNSW (`ef=96`) reaches `96.83%` Recall@10 in `1419.5` evals (`ef=160`: `99.25%` in `1978.1` evals), outperforming IVF-Flat (`nprobe=32`: `94.08%` in `2020.5` evals) and LSH-SimHash (`L=28,b=6`: `83.75%` in `1648.3` evals).
- **Python Wall-Clock Trade-off**: Vectorized NumPy `IVF-Flat` (`0.3457 ms` at `94.08%` recall) beats pure-Python graph-traversal `HNSW` (`2.4429 ms`), highlighting interpreter loop overhead vs vectorized BLAS.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/run_benchmark.py`

## Verified References
- https://github.com/facebookresearch/faiss/wiki/Faiss-indexes
- https://github.com/nmslib/hnswlib
- https://github.com/erikbern/ann-benchmarks

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
