# Streaming Cardinality Sketches Benchmark (HyperLogLog / LogLog+LC / LinearCounting / KMV)

- **Batch / Slot**: `20261231-g28q` / `P04`
- **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/benchmark.py`

## Overview
Fixed ~1 KB payload streaming distinct-count benchmark comparing HyperLogLog(p=10), LogLog+LC(p=10), LinearCounting(8192 bits), and KMV(k=128) across N=200 to 160,000 over 15 independent hash seeds.

## Core Mechanism
SplitMix64 independent multiplicative XOR seed mixing, exact Flajolet alpha_m constants, small-range LinearCounting bias correction, and saturation regime stress testing.

## Key Empirical / Functional Findings
Below N=20k, LinearCounting(8192b) achieves <0.7% median relative error, but past its ~73.8k saturation threshold error spikes to 53%+ at N=160k. HyperLogLog(p=10) stays stable around 1.6%–3.5% across 200..160k (~0.63 us/elem), tracking theoretical 3.25% RSE.

## Benchmark Visual
![Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- https://apache.github.io/datasketches-python/5.0.2/distinct_counting/hyper_log_log.html
- https://github.com/apache/datasketches-cpp
- https://github.com/apache/datasketches-python

**Gap Analysis**: Compared against Apache DataSketches C++/Python, this benchmark equalizes logical payload (~1 KB) across all four classical distinct-count sketches and directly visualizes the LinearCounting saturation cliff vs HLL theoretical 3.25% RSE.

## Verification & Independent Review
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
