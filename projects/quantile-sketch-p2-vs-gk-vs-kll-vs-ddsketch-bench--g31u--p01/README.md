# Streaming Quantile Sketches Benchmark (P² vs GK vs KLL vs DDSketch)

**Batch**: `20261231-g31u` | **Slot**: `P01` | **Category**: `F` | **Stage**: `V3`

## Overview
Controlled multi-seed benchmark comparing Jain-Chlamtac P², Greenwald-Khanna (GK), Karnin-Lang-Liberty (KLL), and DDSketch across 4 streaming regimes (Uniform, LogNormal Skew, Pareto Heavy Tail, Bimodal Drift) with serialized byte-footprint Pareto frontiers and separated ingestion/query latency.

## Core Mechanism
Deterministic GK midpoint-rank summary, exact weight-conserving KLL compactor (`sum((1<<lvl)*len)==n`), log-space overflow-safe DDSketch (`min_value=1e-300`), and O(1) P² marker interpolation evaluated with interval rank error and median+IQR statistics over 8 seeds.

## Reference Projects & Gap Analysis
- https://github.com/PavelVesely/t-digest
- https://github.com/tomtomwombat/quantile-sketch
- https://github.com/DataDog/sketches-py/blob/master/README.md
- https://github.com/tdunning/t-digest

**Gap Analysis**: Reference implementations each optimize a single sketch family without an apples-to-apples serialized-byte comparison or heavy-tail rank-vs-value error separation; this lab benchmark unifies all 4 families under identical streams, exact byte accounting, and Pareto trade-off plots.

## Benchmark Visualization (V2 Verified)

![Benchmark Results](assets/benchmark.png)

## Verified V2 Results & Testing
- **Pareto Heavy Tail (p99, n=15,000, 8 seeds)**: `DDSketch (a=0.01)` median relative error **0.0030** (`4120 B`, `4.27 ms` ingest, `74.3 µs` query) vs `P2 (3 inst)` **0.0656** (`480 B`, `48.19 ms`), `GK (eps=0.005)` **0.1821** (`4404 B`, `20.76 ms`), `KLL (k=128)` **0.2680** (`1520 B`, `12.37 ms`).
- **KLL Weight Invariant**: Verified `total_weight() == 10000` exactly across `k ∈ {8, 16, 32, 128}`.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P01` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)): Fixed GK p99 max-fallback bias via midpoint-rank selection (eps=0.005); fixed KLL odd-buffer weight-conservation bug so total_weight==n exactly; lowered DDSketch min_value to 1e-300 with log-space overflow clamp; switched to serialized byte accounting, interval rank error, separated ingestion/query timing, shared top legend, and unclipped DDSketch label.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/benchmark.py`
